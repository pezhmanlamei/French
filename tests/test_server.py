"""End-to-end through a real MCP client session (in memory)."""

import anyio
import pytest
from mcp import Client

from french_teacher_fa.server import create_server
from french_teacher_fa.store import Store


def run(coro):
    return anyio.run(coro)


async def _flow():
    async with Client(create_server(Store(":memory:"))) as c:
        tools = {t.name for t in (await c.list_tools()).tools}
        assert {"start_session", "save_lesson", "create_exercises", "check_answers", "record_feedback"} <= tools

        r = await c.call_tool("find_course_unit", {"query": "partitif"})
        assert r.structured_content["textbook_matches"][0]["unit"] == "5"
        assert r.structured_content["textbook_matches"][0]["stage"] == "A1.2"

        r = await c.call_tool(
            "save_lesson",
            {"title": "Au restaurant", "source_text": "Je voudrais du pain.", "summary_fa": "سفارش در رستوران", "unit": "5"},
        )
        lid = r.structured_content["lesson_id"]

        r = await c.call_tool(
            "add_vocabulary",
            {"lesson_id": lid, "items": [{"french": "le pain", "persian": "نان", "gender": "m", "ipa": "/pɛ̃/"}]},
        )
        assert r.structured_content["added"] == ["le pain"]

        r = await c.call_tool(
            "create_exercises",
            {
                "title": "Restaurant",
                "lesson_id": lid,
                "exercises": [
                    {"type": "fill_in_blank", "skill": "grammar", "instructions_fa": "جای خالی را پر کنید",
                     "prompt": "Je voudrais ___ pain.", "answers": ["du"], "explanation_fa": "pain مذکر است"},
                    {"type": "translation_fa_to_fr", "skill": "writing", "instructions_fa": "ترجمه کنید",
                     "prompt": "من آب می‌خواهم.", "answers": ["Je veux de l'eau", "Je voudrais de l'eau"]},
                ],
            },
        )
        view = r.structured_content
        assert "answers" not in view["exercises"][0]

        r = await c.call_tool(
            "check_answers",
            {"set_id": view["id"], "answers": [{"number": 1, "answer": "de la"}, {"number": 2, "answer": "je voudrais de l’eau."}]},
        )
        assert [x["verdict"] for x in r.structured_content["results"]] == ["wrong", "correct"]

        r = await c.call_tool(
            "record_feedback",
            {"feedback_fa": "آفرین", "set_id": view["id"], "score": 50,
             "mistakes": [{"category": "gender", "wrong": "de la pain", "correct": "du pain"}]},
        )
        assert r.structured_content["mistakes_saved"] == 1

        r = await c.call_tool("start_session", {})
        s = r.structured_content
        assert s["lessons_total"] == 1 and s["reviews_due"] == 1
        assert s["weak_points"][0]["category"] == "gender"

        bad = await c.call_tool("record_feedback", {"feedback_fa": "x", "mistakes": [{"category": "nope", "wrong": "a", "correct": "b"}]})
        assert bad.is_error

        p = await c.get_prompt("daily_lesson", {"content": "Bonjour à tous ! Aujourd'hui : les articles partitifs."})
        assert "les articles partitifs" in p.messages[0].content.text

        res = await c.read_resource("teacher://guide-fa")
        assert "اشتباه" in res.contents[0].text


def test_full_lesson_flow():
    run(_flow)
