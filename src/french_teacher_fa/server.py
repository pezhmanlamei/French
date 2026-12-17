"""MCP server: a French teacher for Persian speakers.

Run with ``french-teacher-fa`` (stdio, for Claude Desktop / Claude Code) or
``french-teacher-fa --http`` (Streamable HTTP on 127.0.0.1:8000/mcp), or
``french-teacher-fa --remote`` (online, with a password sign-in, for the Claude phone app: docs/remote.md).
"""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
from typing import Annotated, Any, Literal

from mcp.server.mcpserver import Image, MCPServer
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from pydantic import BaseModel, Field

from . import __version__
from .curriculum import A1_TERM_SESSIONS, ROADMAP, find_stages, find_units, load_curriculum, sessions_for_unit, stage_for_unit
from . import lesson_page, speech, telegram_import
from .dictionary import lookup
from .library import get_plan, load_library, summary
from .store import Store
from .teacher import (
    CONVERSATION,
    DAILY_LESSON,
    FEEDBACK,
    GUIDE_FA,
    INSTRUCTIONS,
    MISTAKE_CATEGORIES,
    REMOTE_NOTE,
    REVIEW_SESSION,
    START_CLASS,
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
    "transformation",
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
    audio_text: str | None = Field(
        None, description="For dictation / listening items: the French the teacher plays with speak(). Hidden from the learner."
    )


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


# Tools that only make sense on the learner's own computer (local folders, its speakers and microphone).
LOCAL_ONLY_TOOLS = ("import_class_export", "get_class_material", "speak", "listen")


def create_server(
    store: Store | None = None,
    *,
    remote: bool = False,
    auth_server_provider: Any = None,
    auth: Any = None,
) -> MCPServer:
    """Build the MCP server. ``remote=True`` is the online connector (phone, claude.ai): tools that
    need the learner's own computer are left out and the teacher is told how to cope without them."""
    mcp = MCPServer(
        name="french-teacher-fa",
        title="معلم فرانسه — French teacher for Persian speakers",
        instructions=INSTRUCTIONS + (REMOTE_NOTE if remote else ""),
        version=__version__,
        auth_server_provider=auth_server_provider,
        auth=auth,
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
        stage: Annotated[str | None, Field(description="Roadmap stage, e.g. A1.2 (see find_course_unit)")] = None,
        textbook: str | None = None,
        current_unit: Annotated[str | None, Field(description="Unit the class is on now, e.g. '5'")] = None,
        goals: str | None = None,
        notes: Annotated[str | None, Field(description="Anything the teacher should remember about the learner")] = None,
    ) -> dict[str, Any]:
        """Save or update facts about the learner (only the fields given are changed)."""
        return db().update_profile(
            name=name, level=level, stage=stage, textbook=textbook, current_unit=current_unit, goals=goals, notes=notes
        )

    # ------------------------------------------------------------- curriculum
    @mcp.tool(annotations=READ)
    def find_course_unit(
        query: Annotated[
            str | None,
            Field(description="A topic or grammar word ('partitif', 'passé composé', 'restaurant'), a stage ('A2.1') or a textbook unit number ('5'). Empty = overview."),
        ] = None,
    ) -> dict[str, Any]:
        """Place a topic on the learner's path: the CEFR roadmap stage (A1.1 … B1.2, book-independent),
        the textbook unit(s) (default Café Crème 1) and the class sessions of a typical 24-session A1
        term that cover it. Query 'session 5' / 'جلسه 5' to see what a class session covers."""
        cur = load_curriculum()
        if not query:
            return {
                "roadmap": [{"stage": st["stage"], "title": st["title"], "can_do": st["can_do"]} for st in ROADMAP],
                "textbook": cur["book"],
                "units": [{"unit": u["unit"], "title": u["title"], "theme": u.get("theme")} for u in cur["units"]],
            }
        m = re.fullmatch(r"(?:session|séance|جلسه)\s*(\d+)", query.strip(), flags=re.I)
        if m:
            sess = next((x for x in A1_TERM_SESSIONS if x["session"] == int(m.group(1))), None)
            return {"query": query, "class_session": sess}
        units = find_units(cur, query)
        return {
            "query": query,
            "roadmap_matches": find_stages(query),
            "textbook": cur["book"],
            "textbook_matches": [
                dict(u, stage=stage_for_unit(cur["book"], u["unit"]), class_sessions=[x["session"] for x in sessions_for_unit(u["unit"])])
                for u in units
            ],
        }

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

    # ----------------------------------------------------- leading the class
    @mcp.tool(annotations=READ)
    def next_lesson() -> dict[str, Any]:
        """Decide what to teach today when the learner has brought no material (or asks «what's next?»).
        Follows the textbook unit in the learner's profile, the lesson library, flashcards due and weak
        points, and returns an agenda for the class. You lead: follow the agenda unless the learner
        brings their own material, which always comes first."""
        s = db()
        profile = s.get_profile()
        unit = str(profile.get("current_unit", "0"))
        status = s.plan_status()
        plans = load_library()
        done = {pid for pid, st in status.items() if st["completed_at"]}
        in_unit = [p for p in plans if p["unit"] == unit]
        pending = [p for p in in_unit if p["id"] not in done]
        due = s.count_due()
        weak = s.mistake_patterns(days=30, limit=3)

        agenda: list[str] = []
        if due:
            agenda.append(f"Warm-up: {min(due, 10)} flashcards (get_due_reviews / record_review), play the French of any card the learner misses with speak().")
        if weak:
            agenda.append("Mini-drill (3–4 items) on the weakest point: " + weak[0]["category"] + ".")
        cur = load_curriculum()
        unit_syllabus = next((u for u in cur["units"] if str(u["unit"]) == unit), None)
        stage_id = profile.get("stage") or stage_for_unit(cur["book"], unit) or "A1.1"
        stage = next((st for st in ROADMAP if st["stage"] == stage_id), None)
        agenda.append(
            "Before teaching: research the topic on the web (rule, usage, one authentic example or cultural note "
            "beyond the textbook) and cite the sources."
        )
        if pending:
            plan = pending[0]
            agenda.append(f"Main lesson: plan '{plan['id']}' — call begin_lesson_plan and teach its class_flow steps in order (the real class's order: text → listen, slow, repeat after me → words → teacher's notes → the book exercises it names), as a live dialogue, one item per turn, each turn ending with a task for the learner; new words and the dialogue as a speak(repeat_after_me=True) drill, then have the learner repeat.")
            recommendation = {"type": "library_plan", "plan": summary(plan)}
        else:
            later = [p for p in plans if p["id"] not in done and _after(p["unit"], unit)]
            agenda.append(
                f"No ready plan left for unit {unit}: build today's lesson yourself from the unit syllabus below "
                "(teach, then save_lesson + add_vocabulary + create_exercises). If the unit is finished, give a short "
                "unit test, then update_profile(current_unit=next unit)."
            )
            recommendation = {
                "type": "build_from_syllabus",
                "unit_syllabus": unit_syllabus,
                "roadmap_stage": stage,
                "next_ready_plan": summary(later[0]) if later else None,
            }
        agenda += [
            "Speaking: 2–3 sentences the learner says aloud; check with listen() if voice is installed, otherwise ask them to type.",
            "Exercises → check_answers → Persian feedback → record_feedback.",
            "Wrap-up in Persian: 3 key points + homework; complete_lesson_plan if a plan was used.",
        ]
        return {
            "current_unit": unit,
            "unit_title": unit_syllabus["title"] if unit_syllabus else None,
            "roadmap_stage": {"stage": stage["stage"], "title": stage["title"], "can_do": stage["can_do"]} if stage else None,
            "class_sessions_for_unit": sessions_for_unit(unit),
            "plans_in_unit": [dict(summary(p), done=p["id"] in done) for p in in_unit],
            "reviews_due": due,
            "weak_points": weak,
            "recommendation": recommendation,
            "agenda": agenda,
        }

    @mcp.tool(annotations=READ)
    def list_lesson_plans(unit: str | None = None) -> dict[str, Any]:
        """The lesson library (ready-made lesson plans), optionally for one unit, with done/not done."""
        status = db().plan_status()
        plans = [p for p in load_library() if unit is None or p["unit"] == str(unit)]
        return {
            "plans": [
                dict(summary(p), done=bool(status.get(p["id"], {}).get("completed_at")), started=p["id"] in status)
                for p in plans
            ]
        }

    @mcp.tool(annotations=WRITE)
    def begin_lesson_plan(plan_id: str) -> dict[str, Any]:
        """Start teaching a library lesson plan: returns the full plan for you to teach in Persian. Its
        'class_flow' is the session's real class order (texts, words, notes, book exercises): follow it
        step by step; the explanation, examples, pitfalls and questions support those steps. It also
        adds its words to the flashcard deck and creates its exercise set (learner version returned under 'exercises'; keep it until after teaching)."""
        plan = get_plan(plan_id)
        if plan is None:
            return {"error": f"No lesson plan '{plan_id}'. Use list_lesson_plans."}
        s = db()
        lesson_id = s.save_lesson(
            title=plan["title"],
            source_text=f"[lesson plan {plan['id']}]",
            source="library",
            summary_fa=" / ".join(plan["objectives_fa"]),
            grammar_points=plan.get("grammar_points", []),
            culture_notes=[plan["culture_fa"]] if plan.get("culture_fa") else [],
            references=plan.get("references", []),
            unit=plan["unit"],
        )
        s.add_vocabulary(plan["vocabulary"], lesson_id=lesson_id)
        set_id = s.save_exercise_set(f"{plan['title']} — تمرین", plan["exercises"], lesson_id=lesson_id)
        s.start_plan(plan["id"], lesson_id, set_id)
        teach = {k: v for k, v in plan.items() if k != "exercises"}
        return {"lesson_id": lesson_id, "plan": teach, "exercises": s.get_exercise_set(set_id)}

    @mcp.tool(annotations=WRITE)
    def complete_lesson_plan(plan_id: str, score: Annotated[float | None, Field(ge=0, le=100)] = None) -> dict[str, Any]:
        """Mark a library lesson plan as done (after its exercises were corrected)."""
        ok = db().complete_plan(plan_id, score)
        return {"completed": ok} if ok else {"error": f"Plan '{plan_id}' was never started."}

    # ------------------------------------------------------ class material
    @mcp.tool(annotations=WRITE)
    def import_class_export(
        folder: Annotated[str, Field(description="Folder of a Telegram Desktop chat export (HTML format) of the learner's class group or channel.")],
    ) -> dict[str, Any]:
        """Index the learner's own class chat export (Telegram Desktop → Export chat history → HTML) so
        you can find what the class did by session, textbook page, exercise or workbook unit.
        Everything stays on this computer: only text and file paths go into the local database.
        Re-importing the same folder refreshes it."""
        path = Path(folder).expanduser()
        try:
            items = telegram_import.read_export(path)
            title = telegram_import.chat_title(path)
        except (OSError, ValueError) as exc:
            return {"error": str(exc)}
        export_id = db().import_class_export(str(path), title, items)
        sessions = sorted({i["session"] for i in items if i["session"]})
        pages = sorted({i["page"] for i in items if i["page"]})
        return {
            "export_id": export_id,
            "title": title,
            "posts": len(items),
            "sessions": sessions,
            "textbook_pages": pages,
            "workbook_units": sorted({i["workbook_unit"] for i in items if i["workbook_unit"]}),
            "photos": sum(len(i["photos"]) for i in items),
            "audio_files": sum(len(i["files"]) for i in items),
        }

    @mcp.tool(annotations=READ, structured_output=False)
    def get_class_material(
        session: Annotated[int | None, Field(description="Class session number (all its posts, plus the exercise posts for its textbook pages).")] = None,
        page: Annotated[int | None, Field(description="Textbook page.")] = None,
        exercise: Annotated[int | None, Field(description="Exercise number on that page / in that workbook unit.")] = None,
        workbook_unit: Annotated[int | None, Field(description="Workbook (cahier d'exercices) unit.")] = None,
        role: Annotated[Literal["material", "exercise", "answer", "explanation"] | None, Field(description="Only this kind of post.")] = None,
        show_images: Annotated[bool, Field(description="Attach the photos (exercise pages, answer keys, slides) as images.")] = True,
        max_images: Annotated[int, Field(ge=0, le=10)] = 4,
    ) -> list[Any]:
        """What the learner's class did: instructions, exercise photos, answer-key photos and audio
        explanations from their imported Telegram export. Use it to teach the same points, to assign
        the real book exercises and to check the learner's answers against the class answer key
        (photos with role 'answer'). Audio files can be transcribed with listen(audio_path=…, language=…).
        Never paste copyrighted pages back verbatim; teach from them."""
        s = db()
        if not s.class_exports():
            return [{"error": "No class export imported yet. Ask the learner for the folder and call import_class_export."}]
        pages = [page] if page else []
        if session is not None and not page:
            sess = next((x for x in A1_TERM_SESSIONS if x["session"] == session), None)
            if sess:
                a, _, b = sess["pages"].replace("–", "-").partition("-")
                pages = list(range(int(a), int(b or a) + 1))
        items = s.class_material(
            session=session if not page else None, pages=pages, exercise=exercise, workbook_unit=workbook_unit, role=role
        )
        images: list[Any] = []
        shown = 0
        for it in items:
            base = Path(it["folder"])
            it["audio_paths"] = [str(base / f) for f in it.pop("files")]
            photo_paths = [str(base / p) for p in it.pop("photos")]
            it["photo_paths"] = photo_paths
            for pp in photo_paths:
                if show_images and shown < max_images and Path(pp).exists():
                    images.append(Image(path=pp))
                    it.setdefault("images_attached", []).append(Path(pp).name)
                    shown += 1
            it.pop("folder")
        summary = {
            "query": {"session": session, "page": page, "pages": pages, "exercise": exercise, "workbook_unit": workbook_unit, "role": role},
            "items": items,
            "images_attached": shown,
            "more_photos": sum(len(i["photo_paths"]) for i in items) - shown,
        }
        return [summary, *images]

    # ------------------------------------------------------------------ voice
    @mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=True))
    async def speak(
        text: Annotated[
            str,
            Field(description="What to say. Keep it short: a word, a sentence, a short dialogue. With repeat_after_me, one phrase per line."),
        ],
        lang: Annotated[Literal["fr", "fa"], Field(description="fr = French voice, fa = Persian voice")] = "fr",
        slow: Annotated[bool, Field(description="Slower speech for new words and dictation")] = False,
        repeat_after_me: Annotated[
            bool,
            Field(
                description="Listen-and-repeat drill: each line is said at normal speed, then slowly, then a pause "
                "for the learner to say it aloud. Use it for new words, a dialogue, a pronunciation point."
            ),
        ] = False,
        male_voice: bool = False,
    ) -> dict[str, Any]:
        """Say something aloud on the learner's computer with a natural neural voice (French or Persian).
        Use voice where it helps pronunciation and listening, not for whole explanations: new words and
        model sentences (repeat_after_me=True, then ask the learner to repeat), a dialogue, a tricky sound
        (liaison, nasal vowels, u/ou, silent letters), dictations. Returns the mp3 path (replayable)."""
        voice = speech.ALT_VOICES[lang] if male_voice else None
        try:
            if repeat_after_me:
                path, lines = await speech.repeat_after_me(text, lang=lang, voice=voice)
            else:
                path, lines = await speech.synthesize(text, lang=lang, slow=slow, voice=voice), None
        except Exception as exc:  # network problems, voice service changes…
            return {"spoken": False, "error": f"Text-to-speech failed: {exc}. Give the IPA and a Persian-script reading instead."}
        played = speech.play_file(path) if speech.autoplay_enabled() else False
        result: dict[str, Any] = {"spoken": played, "audio_file": str(path), "text": text, "lang": lang}
        if lines:
            result["drill_lines"] = lines
            result["next"] = "Ask the learner to repeat each line aloud during the pauses, then check one or two with listen(expected_text=…)."
        return result

    @mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
    def listen(
        expected_text: Annotated[
            str | None, Field(description="The French sentence the learner was asked to say (for pronunciation checking).")
        ] = None,
        seconds: Annotated[float, Field(ge=1, le=60, description="How long to record from the microphone.")] = 6,
        audio_path: Annotated[
            str | None, Field(description="Instead of recording: an audio file, e.g. a Telegram voice note (.ogg) or a phone recording.")
        ] = None,
        language: Annotated[Literal["fr", "fa"], Field(description="fr for the learner's French; fa to transcribe a Persian explanation.")] = "fr",
    ) -> dict[str, Any]:
        """Hear the learner speak French: record from the microphone (tell them to start speaking right
        after calling) or read an audio file, transcribe it offline and, if expected_text is given,
        compare word by word. Words heard differently or with low confidence point to pronunciation
        problems: explain them in Persian. Needs the optional 'voice' install."""
        ok, msg = speech.voice_available()
        if not ok:
            return {"error": msg, "fallback": "Ask the learner to use their app's voice dictation, or to type what they said."}
        try:
            source = str(Path(audio_path).expanduser()) if audio_path else speech.record(seconds)
            result = speech.transcribe(source, language=language)
        except Exception as exc:
            return {"error": f"Could not record or transcribe: {exc}"}
        if expected_text:
            result["comparison"] = speech.compare(expected_text, result["heard"])
            result["expected"] = expected_text
        return result

    # ------------------------------------------------------- interactive lesson page
    app_only = {"ui": {"visibility": ["app"]}}

    @mcp.tool(annotations=READ, meta={"ui": {"resourceUri": lesson_page.APP_URI}})
    def show_lesson(
        plan_id: Annotated[str, Field(description="Lesson plan id from list_lesson_plans / next_lesson.")],
        open_in_browser: Annotated[
            bool, Field(description="Also open the page in the learner's web browser (use when the chat cannot show it).")
        ] = False,
    ) -> CallToolResult:
        """Show the learner the lesson as an interactive page: the Persian explanation, a play / slow /
        say-it button beside every French word and sentence (pronunciation checked through the
        microphone), and the exercises answered and checked in place. In Claude Desktop and claude.ai it
        appears inside the chat; elsewhere set open_in_browser. Use it for review or homework at the end
        of a session, never instead of teaching live in the conversation."""
        plan = get_plan(plan_id)
        if not plan:
            return CallToolResult(content=[TextContent(type="text", text=f"No lesson plan '{plan_id}'. Call list_lesson_plans.")], is_error=True)
        info: dict[str, Any] = {"plan_id": plan_id, "title": plan["title"]}
        text = (
            f"The interactive page for « {plan['title']} » is shown to the learner (play, slow, say-it buttons; "
            "exercises checked on the page; they can send you their answers from it). Teach alongside it in Persian; "
            "if they say they cannot see it, call show_lesson again with open_in_browser=true."
        )
        if open_in_browser:
            out = speech.audio_dir().parent / "pages"
            out.mkdir(parents=True, exist_ok=True)
            path = out / f"{plan_id}.html"
            path.write_text(lesson_page.render(plan), encoding="utf-8")
            info["page_file"] = str(path)
            info["opened"] = speech.play_file(path)
            text += f" Page file: {path}"
        return CallToolResult(content=[TextContent(type="text", text=text)], structured_content=info)

    @mcp.tool(annotations=READ, meta=app_only)
    def lesson_page_content(plan_id: str) -> CallToolResult:
        """(For the lesson page.) The page markup of a lesson plan."""
        plan = get_plan(plan_id)
        if not plan:
            return CallToolResult(content=[TextContent(type="text", text="not found")], is_error=True)
        return CallToolResult(
            content=[TextContent(type="text", text=f"Lesson page for {plan_id}")],
            structured_content={"plan_id": plan_id, "html": lesson_page.body(plan)},
        )

    @mcp.tool(annotations=READ, meta=app_only)
    async def lesson_audio(text: str, slow: bool = False, lang: Literal["fr", "fa"] = "fr") -> CallToolResult:
        """(For the lesson page.) The neural-voice audio of a word or sentence, as a data: URI."""
        import base64

        try:
            path = await speech.synthesize(text, lang=lang, slow=slow)
        except Exception as exc:
            return CallToolResult(content=[TextContent(type="text", text=f"Text-to-speech failed: {exc}")], is_error=True)
        uri = "data:audio/mpeg;base64," + base64.b64encode(path.read_bytes()).decode()
        return CallToolResult(content=[TextContent(type="text", text="audio")], structured_content={"data_uri": uri})

    @mcp.tool(annotations=READ, meta=app_only)
    def check_pronunciation(audio_base64: str, expected_text: str, mime_type: str = "audio/webm") -> CallToolResult:
        """(For the lesson page.) Transcribe the learner's recording and compare it with the sentence."""
        import base64
        import tempfile

        ok, msg = speech.voice_available()
        if not ok:
            info: dict[str, Any] = {"error": "گوش دادن نصب نشده است؛ جمله را بلند بگویید و ادامه دهید. (" + msg + ")"}
        else:
            suffix = ".ogg" if "ogg" in mime_type else ".mp4" if "mp4" in mime_type else ".webm"
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
                f.write(base64.b64decode(audio_base64))
            try:
                info = speech.transcribe(f.name, language="fr")
                info["comparison"] = speech.compare(expected_text, info["heard"])
            except Exception as exc:
                info = {"error": f"صدا پردازش نشد: {exc}"}
            finally:
                Path(f.name).unlink(missing_ok=True)
        return CallToolResult(content=[TextContent(type="text", text=json.dumps(info, ensure_ascii=False))], structured_content=info)

    @mcp.resource(
        lesson_page.APP_URI,
        title="Interactive lesson page",
        mime_type=lesson_page.APP_MIME,
        meta={"ui": {"permissions": {"microphone": {}}, "csp": {"resourceDomains": ["https://fonts.googleapis.com", "https://fonts.gstatic.com"]}}},
    )
    def lesson_app() -> str:
        return lesson_page.app_html(__version__)

    # ---------------------------------------------------------------- prompts
    @mcp.prompt(title="کلاس امروز — Start today's class (the teacher leads)")
    def start_class() -> str:
        """No material today? The teacher decides what to teach, runs the class and gives homework."""
        return START_CLASS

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

    @mcp.resource("teacher://roadmap", title="CEFR roadmap A1–B1", mime_type="application/json")
    def roadmap() -> str:
        """The teacher's book-independent A1.1 → B1.2 roadmap."""
        return json.dumps(ROADMAP, ensure_ascii=False, indent=2)

    @mcp.resource("teacher://curriculum", title="Textbook map", mime_type="application/json")
    def curriculum() -> str:
        """The textbook's unit map (default: Café Crème 1)."""
        return json.dumps(load_curriculum(), ensure_ascii=False, indent=2)

    if remote:
        for name in LOCAL_ONLY_TOOLS:
            mcp.remove_tool(name)
    return mcp


def _after(unit: str, current: str) -> bool:
    try:
        return int(unit) > int(current)
    except ValueError:
        return unit > current


def main() -> None:
    parser = argparse.ArgumentParser(description="French teacher for Persian speakers (MCP server).")
    parser.add_argument("--http", action="store_true", help="Serve Streamable HTTP instead of stdio.")
    parser.add_argument(
        "--remote",
        action="store_true",
        help="Serve online for the Claude apps (phone too): HTTP with a password sign-in. See docs/remote.md.",
    )
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=None)
    args = parser.parse_args()
    if args.remote or os.environ.get("FRENCH_TEACHER_REMOTE") == "1":
        from .remote import run_remote

        run_remote(host=args.host or "0.0.0.0", port=args.port)
        return
    server = create_server()
    if args.http:
        # Audio would play on the server, not the learner's device.
        os.environ.setdefault("FRENCH_TEACHER_AUTOPLAY", "0")
        server.run("streamable-http", host=args.host or "127.0.0.1", port=args.port or 8000)
    else:
        server.run()


if __name__ == "__main__":
    main()
