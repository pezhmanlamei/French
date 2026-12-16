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
