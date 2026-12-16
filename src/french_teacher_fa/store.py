"""SQLite storage for lessons, vocabulary, exercises, answers and mistakes.

Everything lives in one local file so a learner's data never leaves their machine.
The default location is ``~/.french-teacher-fa/teacher.db``; set the
``FRENCH_TEACHER_DATA_DIR`` environment variable to put it somewhere else
(for example a synced folder).
"""

from __future__ import annotations

import json
import os
import sqlite3
from collections.abc import Iterable
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .grading import grade
from .srs import MAX_BOX, next_box, next_due

SCHEMA = """
CREATE TABLE IF NOT EXISTS profile (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lessons (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at      TEXT NOT NULL,
    lesson_date     TEXT NOT NULL,
    title           TEXT NOT NULL,
    source          TEXT NOT NULL,
    source_text     TEXT NOT NULL,
    summary_fa      TEXT NOT NULL DEFAULT '',
    grammar_points  TEXT NOT NULL DEFAULT '[]',
    culture_notes   TEXT NOT NULL DEFAULT '[]',
    references_json TEXT NOT NULL DEFAULT '[]',
    unit            TEXT
);

CREATE TABLE IF NOT EXISTS vocabulary (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    french         TEXT NOT NULL,
    french_key     TEXT NOT NULL UNIQUE,
    persian        TEXT NOT NULL,
    ipa            TEXT,
    part_of_speech TEXT,
    gender         TEXT,
    example_fr     TEXT,
    example_fa     TEXT,
    notes          TEXT,
    lesson_id      INTEGER REFERENCES lessons(id),
    box            INTEGER NOT NULL DEFAULT 1,
    due_date       TEXT NOT NULL,
    reviews        INTEGER NOT NULL DEFAULT 0,
    correct        INTEGER NOT NULL DEFAULT 0,
    created_at     TEXT NOT NULL,
    last_reviewed  TEXT
);

CREATE TABLE IF NOT EXISTS exercise_sets (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    lesson_id  INTEGER REFERENCES lessons(id),
    title      TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS exercises (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    set_id          INTEGER NOT NULL REFERENCES exercise_sets(id),
    number          INTEGER NOT NULL,
    type            TEXT NOT NULL,
    skill           TEXT NOT NULL,
    instructions_fa TEXT NOT NULL,
    prompt          TEXT NOT NULL,
    options         TEXT NOT NULL DEFAULT '[]',
    answers         TEXT NOT NULL DEFAULT '[]',
    explanation_fa  TEXT NOT NULL DEFAULT '',
    open_ended      INTEGER NOT NULL DEFAULT 0,
    audio_text      TEXT
);

CREATE TABLE IF NOT EXISTS attempts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    exercise_id  INTEGER NOT NULL REFERENCES exercises(id),
    answer       TEXT NOT NULL,
    verdict      TEXT NOT NULL,
    created_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS feedback (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    set_id      INTEGER REFERENCES exercise_sets(id),
    score       REAL,
    feedback_fa TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS mistakes (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    set_id         INTEGER REFERENCES exercise_sets(id),
    category       TEXT NOT NULL,
    wrong          TEXT NOT NULL,
    correct        TEXT NOT NULL,
    explanation_fa TEXT NOT NULL DEFAULT '',
    created_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS activity (
    day TEXT PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS class_exports (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    folder      TEXT NOT NULL UNIQUE,
    title       TEXT NOT NULL,
    imported_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS class_material (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    export_id     INTEGER NOT NULL REFERENCES class_exports(id) ON DELETE CASCADE,
    msg_id        INTEGER NOT NULL,
    msg_date      TEXT,
    session       INTEGER,
    page          INTEGER,
    exercises     TEXT NOT NULL DEFAULT '[]',
    workbook_unit INTEGER,
    role          TEXT NOT NULL,
    kind          TEXT NOT NULL,
    text          TEXT NOT NULL DEFAULT '',
    photos        TEXT NOT NULL DEFAULT '[]',
    files         TEXT NOT NULL DEFAULT '[]'
);
CREATE INDEX IF NOT EXISTS idx_material_page ON class_material(page);
CREATE INDEX IF NOT EXISTS idx_material_session ON class_material(session);

CREATE TABLE IF NOT EXISTS plan_progress (
    plan_id      TEXT PRIMARY KEY,
    started_at   TEXT NOT NULL,
    completed_at TEXT,
    score        REAL,
    lesson_id    INTEGER REFERENCES lessons(id),
    set_id       INTEGER REFERENCES exercise_sets(id)
);
"""

EXERCISE_TYPES = {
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
}

SKILLS = {"vocabulary", "grammar", "reading", "writing", "listening", "speaking", "pronunciation", "culture"}


def default_data_dir() -> Path:
    env = os.environ.get("FRENCH_TEACHER_DATA_DIR")
    if env:
        return Path(env).expanduser()
    return Path.home() / ".french-teacher-fa"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _today() -> date:
    return date.today()


def french_key(text: str) -> str:
    """Key used to de-duplicate vocabulary: case and spacing do not matter."""
    return " ".join(text.replace("’", "'").lower().split())


class Store:
    def __init__(self, db_path: str | Path | None = None, today: date | None = None):
        if db_path is None:
            data_dir = default_data_dir()
            data_dir.mkdir(parents=True, exist_ok=True)
            db_path = data_dir / "teacher.db"
        self.db_path = str(db_path)
        self._fixed_today = today
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)
        self._migrate()
        self.conn.commit()

    def _migrate(self) -> None:
        """Bring databases made by older versions up to date."""
        cols = {r["name"] for r in self.conn.execute("PRAGMA table_info(exercises)")}
        if "audio_text" not in cols:
            self.conn.execute("ALTER TABLE exercises ADD COLUMN audio_text TEXT")

    # ------------------------------------------------------------------ utils
    def today(self) -> date:
        return self._fixed_today or _today()

    def _touch_activity(self) -> None:
        self.conn.execute("INSERT OR IGNORE INTO activity(day) VALUES (?)", (self.today().isoformat(),))

    def close(self) -> None:
        self.conn.close()

    # ---------------------------------------------------------------- profile
    def get_profile(self) -> dict[str, Any]:
        rows = self.conn.execute("SELECT key, value FROM profile").fetchall()
        return {r["key"]: json.loads(r["value"]) for r in rows}

    def update_profile(self, **fields: Any) -> dict[str, Any]:
        for key, value in fields.items():
            if value is None:
                continue
            self.conn.execute(
                "INSERT INTO profile(key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, json.dumps(value, ensure_ascii=False)),
            )
        self.conn.commit()
        return self.get_profile()

    # ---------------------------------------------------------------- lessons
    def save_lesson(
        self,
        *,
        title: str,
        source_text: str,
        source: str = "telegram",
        summary_fa: str = "",
        grammar_points: Iterable[str] = (),
        culture_notes: Iterable[str] = (),
        references: Iterable[str] = (),
        unit: str | None = None,
        lesson_date: str | None = None,
    ) -> int:
        cur = self.conn.execute(
            "INSERT INTO lessons(created_at, lesson_date, title, source, source_text, summary_fa, "
            "grammar_points, culture_notes, references_json, unit) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (
                _now(),
                lesson_date or self.today().isoformat(),
                title,
                source,
                source_text,
                summary_fa,
                json.dumps(list(grammar_points), ensure_ascii=False),
                json.dumps(list(culture_notes), ensure_ascii=False),
                json.dumps(list(references), ensure_ascii=False),
                unit,
            ),
        )
        self._touch_activity()
        self.conn.commit()
        return int(cur.lastrowid)

    def _lesson_row(self, row: sqlite3.Row, full: bool) -> dict[str, Any]:
        out = {
            "id": row["id"],
            "date": row["lesson_date"],
            "title": row["title"],
            "source": row["source"],
            "unit": row["unit"],
            "summary_fa": row["summary_fa"],
            "grammar_points": json.loads(row["grammar_points"]),
        }
        if full:
            out["source_text"] = row["source_text"]
            out["culture_notes"] = json.loads(row["culture_notes"])
            out["references"] = json.loads(row["references_json"])
            out["vocabulary"] = [
                self._vocab_row(v)
                for v in self.conn.execute("SELECT * FROM vocabulary WHERE lesson_id = ? ORDER BY id", (row["id"],))
            ]
            out["exercise_sets"] = [
                dict(s)
                for s in self.conn.execute(
                    "SELECT id, title, created_at FROM exercise_sets WHERE lesson_id = ? ORDER BY id", (row["id"],)
                )
            ]
        return out

    def get_lesson(self, lesson_id: int) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
        return self._lesson_row(row, full=True) if row else None

    def list_lessons(self, limit: int = 10, query: str | None = None) -> list[dict[str, Any]]:
        if query:
            like = f"%{query}%"
            rows = self.conn.execute(
                "SELECT * FROM lessons WHERE title LIKE ? OR source_text LIKE ? OR summary_fa LIKE ? "
                "ORDER BY id DESC LIMIT ?",
                (like, like, like, limit),
            )
        else:
            rows = self.conn.execute("SELECT * FROM lessons ORDER BY id DESC LIMIT ?", (limit,))
        return [self._lesson_row(r, full=False) for r in rows]

    # ------------------------------------------------------------- vocabulary
    def _vocab_row(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "french": row["french"],
            "persian": row["persian"],
            "ipa": row["ipa"],
            "part_of_speech": row["part_of_speech"],
            "gender": row["gender"],
            "example_fr": row["example_fr"],
            "example_fa": row["example_fa"],
            "notes": row["notes"],
            "box": row["box"],
            "due_date": row["due_date"],
            "reviews": row["reviews"],
            "correct": row["correct"],
        }

    def add_vocabulary(self, items: Iterable[dict[str, Any]], lesson_id: int | None = None) -> dict[str, list[str]]:
        added: list[str] = []
        updated: list[str] = []
        today = self.today().isoformat()
        for item in items:
            fr = (item.get("french") or "").strip()
            fa = (item.get("persian") or "").strip()
            if not fr or not fa:
                continue
            key = french_key(fr)
            existing = self.conn.execute("SELECT id FROM vocabulary WHERE french_key = ?", (key,)).fetchone()
            fields = {k: item.get(k) for k in ("ipa", "part_of_speech", "gender", "example_fr", "example_fa", "notes")}
            if existing:
                # Keep the learning history; only fill in or refresh the descriptive fields.
                self.conn.execute(
                    "UPDATE vocabulary SET persian = ?, "
                    "ipa = COALESCE(?, ipa), part_of_speech = COALESCE(?, part_of_speech), "
                    "gender = COALESCE(?, gender), example_fr = COALESCE(?, example_fr), "
                    "example_fa = COALESCE(?, example_fa), notes = COALESCE(?, notes) WHERE id = ?",
                    (fa, *fields.values(), existing["id"]),
                )
                updated.append(fr)
            else:
                self.conn.execute(
                    "INSERT INTO vocabulary(french, french_key, persian, ipa, part_of_speech, gender, example_fr, "
                    "example_fa, notes, lesson_id, box, due_date, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,1,?,?)",
                    (fr, key, fa, *fields.values(), lesson_id, today, _now()),
                )
                added.append(fr)
        self._touch_activity()
        self.conn.commit()
        return {"added": added, "updated": updated}

    def find_word(self, french: str) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM vocabulary WHERE french_key = ?", (french_key(french),)).fetchone()
        return self._vocab_row(row) if row else None

    def search_vocabulary(self, query: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        if query:
            like = f"%{query}%"
            rows = self.conn.execute(
                "SELECT * FROM vocabulary WHERE french LIKE ? OR persian LIKE ? ORDER BY french LIMIT ?",
                (like, like, limit),
            )
        else:
            rows = self.conn.execute("SELECT * FROM vocabulary ORDER BY id DESC LIMIT ?", (limit,))
        return [self._vocab_row(r) for r in rows]

    def due_reviews(self, limit: int = 20) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM vocabulary WHERE due_date <= ? ORDER BY box ASC, due_date ASC, id ASC LIMIT ?",
            (self.today().isoformat(), limit),
        )
        return [self._vocab_row(r) for r in rows]

    def count_due(self) -> int:
        return int(
            self.conn.execute(
                "SELECT COUNT(*) FROM vocabulary WHERE due_date <= ?", (self.today().isoformat(),)
            ).fetchone()[0]
        )

    def record_review(self, french: str, correct: bool) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM vocabulary WHERE french_key = ?", (french_key(french),)).fetchone()
        if row is None:
            return None
        box = next_box(row["box"], correct)
        due = next_due(box, self.today())
        self.conn.execute(
            "UPDATE vocabulary SET box = ?, due_date = ?, reviews = reviews + 1, correct = correct + ?, "
            "last_reviewed = ? WHERE id = ?",
            (box, due.isoformat(), 1 if correct else 0, _now(), row["id"]),
        )
        self._touch_activity()
        self.conn.commit()
        return self.find_word(french)

    # -------------------------------------------------------------- exercises
    def save_exercise_set(self, title: str, exercises: list[dict[str, Any]], lesson_id: int | None = None) -> int:
        if not exercises:
            raise ValueError("An exercise set needs at least one exercise.")
        cur = self.conn.execute(
            "INSERT INTO exercise_sets(lesson_id, title, created_at) VALUES (?,?,?)", (lesson_id, title, _now())
        )
        set_id = int(cur.lastrowid)
        for number, ex in enumerate(exercises, start=1):
            ex_type = ex.get("type", "fill_in_blank")
            answers = ex.get("answers") or []
            open_ended = bool(ex.get("open_ended")) or ex_type in {"free_writing", "speaking"} or not answers
            self.conn.execute(
                "INSERT INTO exercises(set_id, number, type, skill, instructions_fa, prompt, options, answers, "
                "explanation_fa, open_ended, audio_text) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    set_id,
                    number,
                    ex_type,
                    ex.get("skill", "grammar"),
                    ex.get("instructions_fa", ""),
                    ex["prompt"],
                    json.dumps(ex.get("options") or [], ensure_ascii=False),
                    json.dumps(answers, ensure_ascii=False),
                    ex.get("explanation_fa", ""),
                    1 if open_ended else 0,
                    ex.get("audio_text"),
                ),
            )
        self._touch_activity()
        self.conn.commit()
        return set_id

    def get_exercise_set(self, set_id: int, include_answers: bool = False) -> dict[str, Any] | None:
        s = self.conn.execute("SELECT * FROM exercise_sets WHERE id = ?", (set_id,)).fetchone()
        if s is None:
            return None
        items = []
        for ex in self.conn.execute("SELECT * FROM exercises WHERE set_id = ? ORDER BY number", (set_id,)):
            item = {
                "number": ex["number"],
                "type": ex["type"],
                "skill": ex["skill"],
                "instructions_fa": ex["instructions_fa"],
                "prompt": ex["prompt"],
                "options": json.loads(ex["options"]),
                "open_ended": bool(ex["open_ended"]),
                "has_audio": bool(ex["audio_text"]),
            }
            if include_answers:
                item["audio_text"] = ex["audio_text"]
                item["answers"] = json.loads(ex["answers"])
                item["explanation_fa"] = ex["explanation_fa"]
            items.append(item)
        out = {"id": s["id"], "lesson_id": s["lesson_id"], "title": s["title"], "exercises": items}
        audio = {
            r["number"]: r["audio_text"]
            for r in self.conn.execute(
                "SELECT number, audio_text FROM exercises WHERE set_id = ? AND audio_text IS NOT NULL ORDER BY number",
                (set_id,),
            )
        }
        if audio and not include_answers:
            out["teacher_only_audio"] = {
                "note": "Play these with speak() when the learner reaches the item. Do not show the text.",
                "items": audio,
            }
        return out

    def check_answers(self, set_id: int, answers: dict[int, str]) -> dict[str, Any] | None:
        s = self.conn.execute("SELECT id FROM exercise_sets WHERE id = ?", (set_id,)).fetchone()
        if s is None:
            return None
        results = []
        counts = {"correct": 0, "accent_error": 0, "wrong": 0, "needs_teacher_review": 0, "unanswered": 0}
        for ex in self.conn.execute("SELECT * FROM exercises WHERE set_id = ? ORDER BY number", (set_id,)):
            given = answers.get(ex["number"])
            expected = json.loads(ex["answers"])
            if given is None or not str(given).strip():
                verdict = "unanswered"
            elif ex["open_ended"]:
                verdict = "needs_teacher_review"
            else:
                verdict = grade(str(given), expected)
            counts[verdict] += 1
            if given is not None and str(given).strip():
                self.conn.execute(
                    "INSERT INTO attempts(exercise_id, answer, verdict, created_at) VALUES (?,?,?,?)",
                    (ex["id"], str(given), verdict, _now()),
                )
            results.append(
                {
                    "number": ex["number"],
                    "type": ex["type"],
                    "prompt": ex["prompt"],
                    "student_answer": given,
                    "expected_answers": expected,
                    "verdict": verdict,
                    "explanation_fa": ex["explanation_fa"],
                }
            )
        self._touch_activity()
        self.conn.commit()
        auto = counts["correct"] + counts["accent_error"] + counts["wrong"]
        return {
            "set_id": set_id,
            "results": results,
            "summary": counts,
            "auto_score_percent": round(100 * counts["correct"] / auto, 1) if auto else None,
        }

    # --------------------------------------------------------------- feedback
    def record_feedback(
        self,
        feedback_fa: str,
        mistakes: Iterable[dict[str, Any]] = (),
        set_id: int | None = None,
        score: float | None = None,
    ) -> int:
        cur = self.conn.execute(
            "INSERT INTO feedback(set_id, score, feedback_fa, created_at) VALUES (?,?,?,?)",
            (set_id, score, feedback_fa, _now()),
        )
        for m in mistakes:
            if not m.get("wrong") or not m.get("correct"):
                continue
            self.conn.execute(
                "INSERT INTO mistakes(set_id, category, wrong, correct, explanation_fa, created_at) VALUES (?,?,?,?,?,?)",
                (set_id, m.get("category", "other"), m["wrong"], m["correct"], m.get("explanation_fa", ""), _now()),
            )
        self._touch_activity()
        self.conn.commit()
        return int(cur.lastrowid)

    def mistake_patterns(self, days: int = 30, limit: int = 5) -> list[dict[str, Any]]:
        since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")
        cats = self.conn.execute(
            "SELECT category, COUNT(*) AS n FROM mistakes WHERE created_at >= ? GROUP BY category "
            "ORDER BY n DESC LIMIT ?",
            (since, limit),
        ).fetchall()
        out = []
        for c in cats:
            examples = self.conn.execute(
                "SELECT wrong, correct, explanation_fa FROM mistakes WHERE category = ? AND created_at >= ? "
                "ORDER BY id DESC LIMIT 3",
                (c["category"], since),
            ).fetchall()
            out.append({"category": c["category"], "count": c["n"], "recent_examples": [dict(e) for e in examples]})
        return out

    # ------------------------------------------------------ class material
    def import_class_export(self, folder: str, title: str, items: list[dict[str, Any]]) -> int:
        row = self.conn.execute("SELECT id FROM class_exports WHERE folder = ?", (folder,)).fetchone()
        if row:
            export_id = row["id"]
            self.conn.execute("DELETE FROM class_material WHERE export_id = ?", (export_id,))
            self.conn.execute("UPDATE class_exports SET title = ?, imported_at = ? WHERE id = ?", (title, _now(), export_id))
        else:
            export_id = int(
                self.conn.execute(
                    "INSERT INTO class_exports(folder, title, imported_at) VALUES (?,?,?)", (folder, title, _now())
                ).lastrowid
            )
        self.conn.executemany(
            "INSERT INTO class_material(export_id, msg_id, msg_date, session, page, exercises, workbook_unit, role, kind, "
            "text, photos, files) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            [
                (
                    export_id, it["id"], it.get("date"), it.get("session"), it.get("page"),
                    json.dumps(it.get("exercises") or []), it.get("workbook_unit"), it["role"], it["kind"],
                    it.get("text", ""), json.dumps(it.get("photos") or [], ensure_ascii=False),
                    json.dumps(it.get("files") or [], ensure_ascii=False),
                )
                for it in items
                if it["kind"] != "other"
            ],
        )
        self.conn.commit()
        return export_id

    def class_exports(self) -> list[dict[str, Any]]:
        return [
            dict(r, items=self.conn.execute("SELECT COUNT(*) FROM class_material WHERE export_id = ?", (r["id"],)).fetchone()[0])
            for r in self.conn.execute("SELECT * FROM class_exports ORDER BY id")
        ]

    def class_material(
        self,
        *,
        session: int | None = None,
        pages: list[int] | None = None,
        exercise: int | None = None,
        workbook_unit: int | None = None,
        role: str | None = None,
        limit: int = 60,
    ) -> list[dict[str, Any]]:
        where, args = [], []
        alt = []
        if session is not None:
            alt.append("m.session = ?")
            args.append(session)
        if pages:
            alt.append(f"m.page IN ({','.join('?' * len(pages))})")
            args.extend(pages)
        if workbook_unit is not None:
            alt.append("m.workbook_unit = ?")
            args.append(workbook_unit)
        if alt:
            where.append("(" + " OR ".join(alt) + ")")
        if role:
            where.append("m.role = ?")
            args.append(role)
        sql = (
            "SELECT m.*, e.folder FROM class_material m JOIN class_exports e ON e.id = m.export_id"
            + (" WHERE " + " AND ".join(where) if where else "")
            + " ORDER BY m.export_id, m.msg_id LIMIT ?"
        )
        rows = self.conn.execute(sql, (*args, limit * 5 if exercise else limit)).fetchall()
        out = []
        for r in rows:
            exs = json.loads(r["exercises"])
            if exercise is not None and exs and exercise not in exs:
                continue
            out.append(
                {
                    "msg_id": r["msg_id"], "date": r["msg_date"], "session": r["session"], "page": r["page"],
                    "exercises": exs, "workbook_unit": r["workbook_unit"], "role": r["role"], "kind": r["kind"],
                    "text": r["text"], "folder": r["folder"],
                    "photos": json.loads(r["photos"]), "files": json.loads(r["files"]),
                }
            )
        return out[:limit]

    # ------------------------------------------------------- lesson-plan log
    def start_plan(self, plan_id: str, lesson_id: int, set_id: int) -> None:
        self.conn.execute(
            "INSERT INTO plan_progress(plan_id, started_at, lesson_id, set_id) VALUES (?,?,?,?) "
            "ON CONFLICT(plan_id) DO UPDATE SET lesson_id = excluded.lesson_id, set_id = excluded.set_id",
            (plan_id, _now(), lesson_id, set_id),
        )
        self._touch_activity()
        self.conn.commit()

    def complete_plan(self, plan_id: str, score: float | None = None) -> bool:
        cur = self.conn.execute(
            "UPDATE plan_progress SET completed_at = ?, score = ? WHERE plan_id = ?", (_now(), score, plan_id)
        )
        self.conn.commit()
        return cur.rowcount > 0

    def plan_status(self) -> dict[str, dict[str, Any]]:
        return {
            r["plan_id"]: {
                "started_at": r["started_at"],
                "completed_at": r["completed_at"],
                "score": r["score"],
                "lesson_id": r["lesson_id"],
                "set_id": r["set_id"],
            }
            for r in self.conn.execute("SELECT * FROM plan_progress")
        }

    # --------------------------------------------------------------- progress
    def streak(self) -> int:
        days = {r["day"] for r in self.conn.execute("SELECT day FROM activity")}
        d = self.today()
        if d.isoformat() not in days:
            d -= timedelta(days=1)  # today not done yet: the streak is still alive until midnight
        n = 0
        while d.isoformat() in days:
            n += 1
            d -= timedelta(days=1)
        return n

    def progress(self, days: int = 30) -> dict[str, Any]:
        since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")
        q = lambda sql, *a: self.conn.execute(sql, a).fetchone()[0]  # noqa: E731
        verdicts = {
            r["verdict"]: r["n"]
            for r in self.conn.execute(
                "SELECT verdict, COUNT(*) AS n FROM attempts WHERE created_at >= ? GROUP BY verdict", (since,)
            )
        }
        auto = sum(verdicts.get(v, 0) for v in ("correct", "accent_error", "wrong"))
        boxes = {r["box"]: r["n"] for r in self.conn.execute("SELECT box, COUNT(*) AS n FROM vocabulary GROUP BY box")}
        last = self.conn.execute("SELECT * FROM lessons ORDER BY id DESC LIMIT 1").fetchone()
        last_feedback = self.conn.execute("SELECT feedback_fa, score, created_at FROM feedback ORDER BY id DESC LIMIT 1").fetchone()
        return {
            "today": self.today().isoformat(),
            "streak_days": self.streak(),
            "lessons_total": q("SELECT COUNT(*) FROM lessons"),
            "lessons_in_period": q("SELECT COUNT(*) FROM lessons WHERE created_at >= ?", since),
            "words_total": q("SELECT COUNT(*) FROM vocabulary"),
            "words_mastered": boxes.get(MAX_BOX, 0),
            "words_by_box": {str(b): boxes.get(b, 0) for b in range(1, MAX_BOX + 1)},
            "reviews_due_today": self.count_due(),
            "exercise_answers_in_period": sum(verdicts.values()),
            "accuracy_percent_in_period": round(100 * verdicts.get("correct", 0) / auto, 1) if auto else None,
            "accent_errors_in_period": verdicts.get("accent_error", 0),
            "top_mistakes": self.mistake_patterns(days=days),
            "last_lesson": self._lesson_row(last, full=False) if last else None,
            "last_feedback": dict(last_feedback) if last_feedback else None,
            "period_days": days,
        }
