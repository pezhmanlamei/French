from pathlib import Path

import anyio
import pytest
from mcp import Client

from french_teacher_fa import speech
from french_teacher_fa.library import load_library, validate
from french_teacher_fa.server import create_server
from french_teacher_fa.store import Store


def test_builtin_plans_are_valid_and_ordered():
    plans = load_library()
    assert plans, "the library ships at least one plan"
    for p in plans:
        validate(p)
        assert p["stage"] in {"A1.1", "A1.2", "A2.1", "A2.2", "B1.1", "B1.2"}
        assert p["references"], "every plan cites its web sources"
    ids = [p["id"] for p in plans]
    assert len(ids) == len(set(ids))


def test_every_plan_follows_the_real_class_order():
    hows = {"listen_repeat", "vocab", "grammar", "note", "book", "practice"}
    for p in load_library():
        flow = p.get("class_flow")
        assert flow, f"{p['id']} has no class_flow"
        assert any(step["how"] == "book" for step in flow), f"{p['id']} names no book exercises"
        for step in flow:
            assert step["how"] in hows and step["title"].strip(), (p["id"], step)
            if step["how"] != "book":  # a book step's title names the page and exercises
                assert step["teach_fa"].strip() or step["fr"], (p["id"], step["title"])


def test_compare_spoken_sentence():
    r = speech.compare("Bonjour, je m'appelle Ali.", "bonjour je m'appelle ali")
    assert r["match_percent"] == 100.0 and not r["wrong"]
    r = speech.compare("Comment allez-vous ?", "comment allé vous")
    assert r["wrong"] == [{"expected": "allez-vous", "heard": "allé vous"}]
    r = speech.compare("Je suis iranien", "je suis")
    assert r["missing"] == ["iranien"]


async def _lead_class(monkeypatch, tmp_path):
    played = []

    async def fake_synth(text, lang="fr", slow=False, voice=None):
        p = tmp_path / f"{lang}.mp3"
        p.write_bytes(b"ID3")
        return p

    monkeypatch.setattr(speech, "synthesize", fake_synth)
    monkeypatch.setattr(speech, "play_file", lambda p: played.append(p) or True)
    monkeypatch.setattr(speech, "voice_available", lambda: (False, "not installed"))

    async with Client(create_server(Store(":memory:"))) as c:
        r = (await c.call_tool("next_lesson", {})).structured_content
        assert r["current_unit"] == "0"
        assert r["roadmap_stage"]["stage"] == "A1.1"
        assert r["recommendation"]["type"] == "library_plan"
        plan_id = r["recommendation"]["plan"]["id"]
        assert any("research" in step.lower() for step in r["agenda"])

        r = (await c.call_tool("begin_lesson_plan", {"plan_id": plan_id})).structured_content
        assert r["plan"]["explanation_fa"]
        ex = r["exercises"]
        assert all("answers" not in e for e in ex["exercises"])
        audio_items = ex["teacher_only_audio"]["items"]
        assert audio_items and all(isinstance(v, str) for v in audio_items.values())
        dictation = next(e for e in ex["exercises"] if e["has_audio"])
        assert "audio_text" not in dictation

        s = (await c.call_tool("start_session", {})).structured_content
        assert s["words_total"] > 10 and s["reviews_due"] == s["words_total"]

        r = (await c.call_tool("complete_lesson_plan", {"plan_id": plan_id, "score": 80})).structured_content
        assert r == {"completed": True}
        r = (await c.call_tool("next_lesson", {})).structured_content
        assert r["recommendation"]["type"] in {"library_plan", "build_from_syllabus"}
        if r["recommendation"]["type"] == "build_from_syllabus":
            assert r["recommendation"]["unit_syllabus"]["title"] == "Bienvenue !"

        r = (await c.call_tool("speak", {"text": "Bonjour", "slow": True})).structured_content
        assert r["spoken"] is True and played

        r = (await c.call_tool("listen", {"expected_text": "Bonjour"})).structured_content
        assert "error" in r and "fallback" in r

        r = (await c.call_tool("find_course_unit", {"query": "subjonctif"})).structured_content
        assert r["roadmap_matches"][0]["stage"] == "B1.1"


def test_teacher_leads_a_library_lesson(monkeypatch, tmp_path):
    anyio.run(_lead_class, monkeypatch, tmp_path)


def test_old_database_is_migrated(tmp_path):
    import sqlite3

    db = tmp_path / "old.db"
    con = sqlite3.connect(db)
    con.execute(
        "CREATE TABLE exercises (id INTEGER PRIMARY KEY AUTOINCREMENT, set_id INTEGER NOT NULL, number INTEGER NOT NULL, "
        "type TEXT NOT NULL, skill TEXT NOT NULL, instructions_fa TEXT NOT NULL, prompt TEXT NOT NULL, "
        "options TEXT NOT NULL DEFAULT '[]', answers TEXT NOT NULL DEFAULT '[]', explanation_fa TEXT NOT NULL DEFAULT '', "
        "open_ended INTEGER NOT NULL DEFAULT 0)"
    )
    con.commit()
    con.close()
    s = Store(db)
    cols = {r["name"] for r in s.conn.execute("PRAGMA table_info(exercises)")}
    assert "audio_text" in cols


async def _sessions():
    async with Client(create_server(Store(":memory:"))) as c:
        r = (await c.call_tool("find_course_unit", {"query": "جلسه 3"})).structured_content
        assert r["class_session"]["unit"] == "1"
        r = (await c.call_tool("find_course_unit", {"query": "session 15"})).structured_content
        assert any("partitive" in t for t in r["class_session"]["topics"])
        await c.call_tool("update_profile", {"current_unit": "1"})
        r = (await c.call_tool("next_lesson", {})).structured_content
        assert [s["session"] for s in r["class_sessions_for_unit"]] == [2, 3, 4]
        assert r["recommendation"]["plan"]["id"] == "a1-1_u01_01_jaime"


def test_term_sessions_and_unit_order():
    anyio.run(_sessions)


def test_every_plan_session_matches_its_unit():
    from french_teacher_fa.curriculum import A1_TERM_SESSIONS

    by_session = {s["session"]: s["unit"] for s in A1_TERM_SESSIONS}
    assert sorted(by_session) == list(range(1, 25))
    for p in load_library():
        if "class_session" in p:
            assert by_session[p["class_session"]] == p["unit"], p["id"]


FIXTURE = Path(__file__).parent / "fixtures" / "tg_export"


def test_telegram_export_parsing():
    from french_teacher_fa.telegram_import import chat_title, persian_ordinal, read_export

    assert [persian_ordinal(w) for w in ("اول", "دوازدهم", "بیست_و_سوم", "۱۲")] == [1, 12, 23, 12]
    items = read_export(FIXTURE)
    assert chat_title(FIXTURE) == "Test class (A1)"
    by_id = {i["id"]: i for i in items}
    assert by_id[11]["session"] == 3 and by_id[11]["page"] == 14 and by_id[11]["exercises"] == [2]
    assert by_id[12]["kind"] == "photo" and by_id[12]["page"] == 14  # photo inherits the instruction's context
    assert by_id[13]["files"] == ["files/Exercice 2 page 14.mp3"]
    assert by_id[14]["role"] == "answer" and by_id[14]["workbook_unit"] == 1 and by_id[14]["exercises"] == [1, 2, 3, 4]
    assert by_id[15]["session"] == 3  # a list of sessions is not a session marker


async def _class_material():
    async with Client(create_server(Store(":memory:"))) as c:
        r = (await c.call_tool("get_class_material", {"page": 14})).content
        assert "No class export" in r[0].text
        r = (await c.call_tool("import_class_export", {"folder": str(FIXTURE)})).structured_content
        assert r["sessions"] == [3] and r["textbook_pages"] == [14] and r["photos"] == 1
        res = await c.call_tool("get_class_material", {"page": 14, "exercise": 2})
        assert res.content[0].type == "text" and res.content[1].type == "image"
        res = await c.call_tool("get_class_material", {"workbook_unit": 1, "role": "answer", "show_images": False})
        assert len(res.content) == 1 and "یونیت 1" in res.content[0].text


def test_class_material_tools():
    anyio.run(_class_material)


def test_every_plan_matches_the_tool_models():
    from french_teacher_fa.library import load_library
    from french_teacher_fa.server import Exercise, VocabItem

    for p in load_library():
        for v in p["vocabulary"]:
            VocabItem.model_validate(v)
        for e in p["exercises"]:
            Exercise.model_validate(e)
        assert any(e["type"] == "dictation" and e.get("audio_text") for e in p["exercises"]), p["id"]


async def _drill(monkeypatch, tmp_path):
    calls = []

    async def fake_synth(text, lang="fr", slow=False, voice=None):
        calls.append((text, slow))
        p = tmp_path / f"{len(calls)}.mp3"
        p.write_bytes(b"\xff\xf3AUDIO")
        return p

    monkeypatch.setattr(speech, "synthesize", fake_synth)
    monkeypatch.setattr(speech, "audio_dir", lambda: tmp_path)
    monkeypatch.setattr(speech, "play_file", lambda p: True)
    async with Client(create_server(Store(":memory:"))) as c:
        r = (await c.call_tool("speak", {"text": "Bonjour.\nVous êtes Madame Martin ?", "repeat_after_me": True})).structured_content
    assert r["drill_lines"] == ["Bonjour.", "Vous êtes Madame Martin ?"]
    assert calls == [("Bonjour.", False), ("Bonjour.", True), ("Vous êtes Madame Martin ?", False), ("Vous êtes Madame Martin ?", True)]
    audio = Path(r["audio_file"]).read_bytes()
    assert audio.count(b"AUDIO") == 4 and len(audio) > 4 * 3000  # phrases plus silent pauses


def test_repeat_after_me_drill(monkeypatch, tmp_path):
    anyio.run(_drill, monkeypatch, tmp_path)


def test_drill_lines_split_sentences():
    assert speech.drill_lines("Bonjour ! Ça va ? Très bien.") == ["Bonjour !", "Ça va ?", "Très bien."]
    assert speech.drill_lines("- je suis\n- tu es\n\n- vous êtes") == ["je suis", "tu es", "vous êtes"]


def test_lesson_page_renders_every_plan():
    from french_teacher_fa import lesson_page

    for p in load_library():
        page = lesson_page.render(p)
        assert page.startswith("<!DOCTYPE html>") and "ftfaInit();" in page
        assert page.count('class="ex card"') == len(p["exercises"])
        assert "<script>" not in lesson_page.body(p)  # injected into the in-chat app as markup only
    md = lesson_page.markdown("### T\n| a | b |\n|---|---|\n| **x** | y |\n- one\n- two")
    assert "<h4>T</h4>" in md and "<b>x</b>" in md and "<li>two</li>" in md
    assert lesson_page.speakable("enchanté(e) / bonjour…") == "enchanté, bonjour"


async def _app(monkeypatch, tmp_path):
    from french_teacher_fa import lesson_page

    async def fake_synth(text, lang="fr", slow=False, voice=None):
        p = tmp_path / "a.mp3"
        p.write_bytes(b"\xff\xf3AUDIO")
        return p

    monkeypatch.setattr(speech, "synthesize", fake_synth)
    monkeypatch.setattr(speech, "voice_available", lambda: (False, "not installed"))
    async with Client(create_server(Store(":memory:"))) as c:
        tools = {t.name: t for t in (await c.list_tools()).tools}
        assert tools["show_lesson"].meta == {"ui": {"resourceUri": lesson_page.APP_URI}}
        assert tools["lesson_audio"].meta["ui"]["visibility"] == ["app"]
        page = (await c.read_resource(lesson_page.APP_URI)).contents[0]
        assert page.mime_type == lesson_page.APP_MIME and "ui/initialize" in page.text
        assert page.meta["ui"]["permissions"] == {"microphone": {}}
        r = await c.call_tool("show_lesson", {"plan_id": "a1-1_u00_01_bienvenue"})
        assert r.structured_content["plan_id"] == "a1-1_u00_01_bienvenue" and "html" not in r.structured_content
        r = await c.call_tool("lesson_page_content", {"plan_id": "a1-1_u00_01_bienvenue"})
        assert 'id="lesson"' in r.structured_content["html"]
        r = await c.call_tool("lesson_audio", {"text": "Bonjour"})
        assert r.structured_content["data_uri"].startswith("data:audio/mpeg;base64,")
        r = await c.call_tool("check_pronunciation", {"audio_base64": "AAAA", "expected_text": "Bonjour"})
        assert "error" in r.structured_content
        r = await c.call_tool("show_lesson", {"plan_id": "nope"})
        assert r.is_error


def test_in_chat_lesson_app(monkeypatch, tmp_path):
    anyio.run(_app, monkeypatch, tmp_path)
