"""The lesson library: ready-made lesson plans the teacher can lead a class from.

Each plan is one JSON file in ``src/french_teacher_fa/lessons/`` (shipped with
the package). The library grows over time: after each real class session the
material is distilled into a new plan (in the teacher's own words, with no
personal data). Learners can add their own plans in a folder named by the
``FRENCH_TEACHER_LIBRARY`` environment variable; a plan there with the same id
replaces the built-in one.

See ``docs/lesson-plan-format.md`` for the format.
"""

from __future__ import annotations

import json
import os
from functools import lru_cache
from importlib import resources
from pathlib import Path
from typing import Any

REQUIRED = ("id", "unit", "order", "title", "objectives_fa", "explanation_fa", "vocabulary", "exercises")


def _unit_key(unit: str) -> tuple[int, str]:
    try:
        return (int(unit), "")
    except ValueError:
        return (10_000, unit)


def plan_sort_key(plan: dict[str, Any]) -> tuple[tuple[int, str], int, str]:
    return (_unit_key(str(plan["unit"])), int(plan.get("order", 0)), plan["id"])


def validate(plan: dict[str, Any], where: str = "") -> None:
    missing = [k for k in REQUIRED if k not in plan]
    if missing:
        raise ValueError(f"Lesson plan {where or plan.get('id')} is missing {missing}")
    for ex in plan["exercises"]:
        if "prompt" not in ex or "type" not in ex:
            raise ValueError(f"Lesson plan {plan['id']}: every exercise needs 'type' and 'prompt'")
    for v in plan["vocabulary"]:
        if not v.get("french") or not v.get("persian"):
            raise ValueError(f"Lesson plan {plan['id']}: every word needs 'french' and 'persian'")


def _read_dir(files: list[Any]) -> dict[str, dict[str, Any]]:
    plans: dict[str, dict[str, Any]] = {}
    for f in files:
        plan = json.loads(f.read_text(encoding="utf-8"))
        validate(plan, where=str(f))
        plan["unit"] = str(plan["unit"])
        plans[plan["id"]] = plan
    return plans


@lru_cache(maxsize=1)
def _builtin() -> dict[str, dict[str, Any]]:
    root = resources.files("french_teacher_fa") / "lessons"
    files = sorted((p for p in root.iterdir() if p.name.endswith(".json")), key=lambda p: p.name)
    return _read_dir(files)


def load_library() -> list[dict[str, Any]]:
    plans = dict(_builtin())
    extra = os.environ.get("FRENCH_TEACHER_LIBRARY")
    if extra:
        d = Path(extra).expanduser()
        if d.is_dir():
            plans.update(_read_dir(sorted(d.glob("*.json"))))
    return sorted(plans.values(), key=plan_sort_key)


def get_plan(plan_id: str) -> dict[str, Any] | None:
    return next((p for p in load_library() if p["id"] == plan_id), None)


def summary(plan: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": plan["id"],
        "unit": plan["unit"],
        "order": plan.get("order", 0),
        "title": plan["title"],
        "level": plan.get("level", "A1"),
        "objectives_fa": plan["objectives_fa"],
        "words": len(plan["vocabulary"]),
        "exercises": len(plan["exercises"]),
    }
