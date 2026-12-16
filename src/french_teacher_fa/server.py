"""MCP server: a French teacher for Persian speakers.

Run with ``french-teacher-fa`` (stdio, for Claude Desktop / Claude Code) or
``french-teacher-fa --http`` (Streamable HTTP on 127.0.0.1:8000/mcp).
"""

from __future__ import annotations

import argparse
import json
from typing import Annotated, Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from . import __version__
from .curriculum import find_units, load_curriculum
from .dictionary import lookup
from .store import Store
from .teacher import (
    CONVERSATION,
    DAILY_LESSON,
    FEEDBACK,
    GUIDE_FA,
    INSTRUCTIONS,
    MISTAKE_CATEGORIES,
    REVIEW_SESSION,
)

ExerciseType = Literal[
    "multiple_choice",
    "fill_in_blank",
    "conjugation",
    "translation_fa_to_fr",
    "translation_fr_to_fa",
    "word_order",
    "matching",
    "dictation",
    "free_writing",
    "speaking",
    "listening",
    "true_false",
]
Skill = Literal["vocabulary", "grammar", "reading", "writing", "listening", "speaking", "pronunciation", "culture"]
MistakeCategory = Literal[tuple(MISTAKE_CATEGORIES)]  # type: ignore[valid-type]


class VocabItem(BaseModel):
    french: str = Field(description="The French word or expression, with its article for nouns: 'la gare', 'le café'.")
    persian: str = Field(description="Meaning in Persian (Farsi).")
    ipa: str | None = Field(None, description="IPA pronunciation, e.g. /ɡaʁ/.")
    part_of_speech: str | None = Field(None, description="nom, verbe, adjectif, expression…")
    gender: Literal["m", "f", "m/f"] | None = None
    example_fr: str | None = Field(None, description="Short example sentence in French.")
    example_fa: str | None = Field(None, description="Persian translation of the example.")
    notes: str | None = Field(None, description="Persian note: irregular plural, false friend, register…")


class Exercise(BaseModel):
    type: ExerciseType
    skill: Skill = "grammar"
    instructions_fa: str = Field(description="What to do, in Persian.")
    prompt: str = Field(description="The item itself, e.g. 'Je ___ (être) étudiant.' Use ___ for blanks.")
    options: list[str] = Field(default_factory=list, description="Choices for multiple_choice / true_false / matching.")
    answers: list[str] = Field(
        default_factory=list,
        description="All accepted answers (exact French). Leave empty for open tasks; they are judged by the teacher.",
    )
    explanation_fa: str = Field("", description="Persian explanation shown when the learner gets it wrong.")
    open_ended: bool = Field(False, description="True if the answer cannot be auto-checked (writing, speaking…).")


class Answer(BaseModel):
    number: int = Field(description="Exercise number, starting at 1.")
    answer: str


class Mistake(BaseModel):
    category: MistakeCategory
    wrong: str = Field(description="What the learner wrote.")
    correct: str = Field(description="The corrected French.")
    explanation_fa: str = Field("", description="Short rule in Persian.")


READ = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False)


def create_server(store: Store | None = None) -> MCPServer:
    mcp = MCPServer(
        name="french-teacher-fa",
        title="معلم فرانسه — French teacher for Persian speakers",
        instructions=INSTRUCTIONS,
        version=__version__,
    )
    state: dict[str, Store] = {}

    def db() -> Store:
        if "store" not in state:
            state["store"] = store or Store()
        return state["store"]

    # ---------------------------------------------------------------- session
    @mcp.tool(annotations=READ)
    def start_session() -> dict[str, Any]:
        """Call this first in every conversation. Returns the learner profile, streak, number of
        flashcards due, top recurring mistakes and the last lesson, so you can greet the learner
        (in Persian) and plan today's work."""
        s = db()
        p = s.progress(days=30)
        profile = s.get_profile()
        return {
            "profile": profile or {"note": "No profile yet: ask the learner their name, level and textbook, then call update_profile."},
            "today": p["today"],
            "streak_days": p["streak_days"],
            "reviews_due": p["reviews_due_today"],
            "words_total": p["words_total"],
            "lessons_total": p["lessons_total"],
            "weak_points": p["top_mistakes"],
            "last_lesson": p["last_lesson"],
            "last_feedback": p["last_feedback"],
            "teaching_language": "Persian (Farsi)",
        }

    @mcp.tool(annotations=WRITE)
    def update_profile(
        name: str | None = None,
        level: Annotated[str | None, Field(description="CEFR level, e.g. A1")] = None,
        textbook: str | None = None,
        current_unit: Annotated[str | None, Field(description="Unit the class is on now, e.g. '5'")] = None,
        goals: str | None = None,
        notes: Annotated[str | None, Field(description="Anything the teacher should remember about the learner")] = None,
    ) -> dict[str, Any]:
        """Save or update facts about the learner (only the fields given are changed)."""
        return db().update_profile(
            name=name, level=level, textbook=textbook, current_unit=current_unit, goals=goals, notes=notes
        )

    # ------------------------------------------------------------- curriculum
    @mcp.tool(annotations=READ)
    def find_course_unit(
        query: Annotated[
            str | None,
            Field(description="Unit number ('5'), or a topic/grammar word ('partitif', 'passé composé', 'restaurant'). Empty = list all units."),
        ] = None,
    ) -> dict[str, Any]:
        """Find which textbook unit(s) (default: Café Crème 1) cover a topic, word or grammar point,
        so today's class material can be linked to the course."""
        cur = load_curriculum()
        if not query:
            return {
                "book": cur["book"],
                "level": cur.get("level"),
                "units": [{"unit": u["unit"], "title": u["title"], "theme": u.get("theme")} for u in cur["units"]],
            }
        return {"book": cur["book"], "query": query, "matches": find_units(cur, query)}

    # ---------------------------------------------------------------- lessons
    @mcp.tool(annotations=WRITE)
    def save_lesson(
        title: Annotated[str, Field(description="Short title, French or Persian.")],
        source_text: Annotated[str, Field(description="The original material exactly as the learner pasted it.")],
        summary_fa: Annotated[str, Field(description="Persian summary of what was taught.")],
        grammar_points: list[str] = [],  # noqa: B006
        culture_notes: list[str] = [],  # noqa: B006
        references: Annotated[list[str], Field(description="URLs of sources used in the deeper research.")] = [],  # noqa: B006
        unit: Annotated[str | None, Field(description="Textbook unit number, if known.")] = None,
        source: str = "telegram",
        lesson_date: Annotated[str | None, Field(description="YYYY-MM-DD; default today.")] = None,
    ) -> dict[str, Any]:
        """Save today's lesson (the pasted class material plus your analysis). Returns lesson_id,
        which you pass to add_vocabulary and create_exercises."""
        lesson_id = db().save_lesson(
            title=title,
            source_text=source_text,
            source=source,
            summary_fa=summary_fa,
            grammar_points=grammar_points,
            culture_notes=culture_notes,
            references=references,
            unit=unit,
            lesson_date=lesson_date,
        )
        return {"lesson_id": lesson_id}

    @mcp.tool(annotations=READ)
    def list_lessons(limit: int = 10, query: str | None = None) -> dict[str, Any]:
        """List recent lessons, newest first. Optional text search in titles, material and summaries."""
        return {"lessons": db().list_lessons(limit=limit, query=query)}

    @mcp.tool(annotations=READ)
    def get_lesson(lesson_id: int) -> dict[str, Any]:
        """Full lesson: original material, analysis, vocabulary and exercise sets."""
        lesson = db().get_lesson(lesson_id)
        return lesson or {"error": f"No lesson {lesson_id}."}

    # ------------------------------------------------------------- vocabulary
    @mcp.tool(annotations=WRITE)
    def add_vocabulary(items: list[VocabItem], lesson_id: int | None = None) -> dict[str, Any]:
        """Add words to the learner's notebook and flashcard deck (spaced repetition). Words already
        in the deck are updated, keeping their review history."""
        return db().add_vocabulary([i.model_dump() for i in items], lesson_id=lesson_id)

    @mcp.tool(annotations=READ)
    def search_vocabulary(query: str | None = None, limit: int = 50) -> dict[str, Any]:
        """Search the learner's word notebook (French or Persian). Empty query = most recent words."""
        return {"words": db().search_vocabulary(query=query, limit=limit)}

    @mcp.tool(annotations=READ)
    def get_due_reviews(limit: int = 15) -> dict[str, Any]:
        """Flashcards due today (Leitner boxes), weakest first. Quiz them one at a time."""
        s = db()
        return {"due_total": s.count_due(), "cards": s.due_reviews(limit=limit)}

    @mcp.tool(annotations=WRITE)
    def record_review(french: str, correct: bool) -> dict[str, Any]:
        """Record the learner's answer to one flashcard. Correct moves the word up a box (seen less
        often); wrong sends it back to box 1 (seen tomorrow)."""
        word = db().record_review(french, correct)
        return word or {"error": f"'{french}' is not in the deck."}

    @mcp.tool(annotations=READ, name="lookup_word")
    def lookup_word(word: str) -> dict[str, Any]:
        """Look up a French word in Wiktionnaire (French Wiktionary): IPA, gender, part of speech,
        French definitions and examples. Use it to check facts before teaching them."""
        return lookup(word)

    # -------------------------------------------------------------- exercises
    @mcp.tool(annotations=WRITE)
    def create_exercises(title: str, exercises: list[Exercise], lesson_id: int | None = None) -> dict[str, Any]:
        """Store an exercise set with its answer key and return the learner's version (no answers).
        Show the learner exactly that version, numbered, with the Persian instructions."""
        s = db()
        set_id = s.save_exercise_set(title, [e.model_dump() for e in exercises], lesson_id=lesson_id)
        return s.get_exercise_set(set_id, include_answers=False) or {}

    @mcp.tool(annotations=READ)
    def get_exercises(set_id: int, include_answers: bool = False) -> dict[str, Any]:
        """Show an exercise set again. include_answers=True only after the learner has answered."""
        return db().get_exercise_set(set_id, include_answers=include_answers) or {"error": f"No exercise set {set_id}."}

    @mcp.tool(annotations=WRITE)
    def check_answers(set_id: int, answers: list[Answer]) -> dict[str, Any]:
        """Check the learner's answers against the stored key. Verdicts: correct, accent_error
        (right except accents), wrong, needs_teacher_review (open tasks: you judge them), unanswered.
        Then give Persian feedback and call record_feedback."""
        result = db().check_answers(set_id, {a.number: a.answer for a in answers})
        return result or {"error": f"No exercise set {set_id}."}

    @mcp.tool(annotations=WRITE)
    def record_feedback(
        feedback_fa: Annotated[str, Field(description="The feedback you gave, in Persian (a short version is fine).")],
        mistakes: list[Mistake] = [],  # noqa: B006
        set_id: int | None = None,
        score: Annotated[float | None, Field(ge=0, le=100)] = None,
    ) -> dict[str, Any]:
        """Save feedback and every mistake (categorised) from exercises or conversation. The mistake log
        drives the weak points shown by start_session and get_progress."""
        fid = db().record_feedback(feedback_fa, [m.model_dump() for m in mistakes], set_id=set_id, score=score)
        return {"feedback_id": fid, "mistakes_saved": len(mistakes)}

    @mcp.tool(annotations=READ)
    def get_progress(days: int = 30) -> dict[str, Any]:
        """Progress report: streak, lessons, words learned and mastered, accuracy, top mistake types."""
        return db().progress(days=days)

    # ---------------------------------------------------------------- prompts
    @mcp.prompt(title="درس روزانه — Daily lesson from class material")
    def daily_lesson(content: str, focus: str = "") -> str:
        """Paste today's material from your French class Telegram; the teacher explains it in Persian,
        researches deeper, talks with you and gives exercises."""
        extra = f"\nThe learner also asked: {focus}\n" if focus else ""
        return DAILY_LESSON.format(content=content, focus=extra)

    @mcp.prompt(title="مرور — Review flashcards and weak points")
    def review_session(limit: str = "15") -> str:
        """Spaced-repetition flashcards plus exercises on your most frequent mistakes."""
        return REVIEW_SESSION.format(limit=limit)

    @mcp.prompt(title="گفتگو — Conversation practice")
    def conversation(topic: str, level: str = "A1") -> str:
        """A short French conversation on a topic, with Persian corrections."""
        return CONVERSATION.format(topic=topic, level=level)

    @mcp.prompt(title="تصحیح — Correct my answers")
    def correct_my_answers(set_id: str, answers: str) -> str:
        """Send your answers to an exercise set (e.g. '1. suis 2. la 3. ...') for correction."""
        return FEEDBACK.format(set_id=set_id, answers=answers, categories=", ".join(MISTAKE_CATEGORIES))

    # -------------------------------------------------------------- resources
    @mcp.resource("teacher://guide-fa", title="راهنمای فارسی", mime_type="text/markdown")
    def guide_fa() -> str:
        """How to use the teacher, and the classic mistakes of Persian speakers learning French (in Persian)."""
        return GUIDE_FA

    @mcp.resource("teacher://method", title="Teaching method", mime_type="text/markdown")
    def method() -> str:
        """The teacher's persona and method (the same text as the server instructions)."""
        return INSTRUCTIONS

    @mcp.resource("teacher://curriculum", title="Course map", mime_type="application/json")
    def curriculum() -> str:
        """The textbook's unit map (default: Café Crème 1)."""
        return json.dumps(load_curriculum(), ensure_ascii=False, indent=2)

    return mcp


def main() -> None:
    parser = argparse.ArgumentParser(description="French teacher for Persian speakers (MCP server).")
    parser.add_argument("--http", action="store_true", help="Serve Streamable HTTP instead of stdio.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    server = create_server()
    if args.http:
        server.run("streamable-http", host=args.host, port=args.port)
    else:
        server.run()


if __name__ == "__main__":
    main()
