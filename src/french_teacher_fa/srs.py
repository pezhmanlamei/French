"""Leitner-box spaced repetition.

A new word starts in box 1 and is due today. A correct answer moves it up one
box, a wrong answer sends it back to box 1. Each box waits longer before the
word comes back. A word in the last box counts as "mastered" (it still comes
back now and then so it is not forgotten).
"""

from __future__ import annotations

from datetime import date, timedelta

# Days to wait before the next review, by box.
INTERVALS = {1: 1, 2: 2, 3: 4, 4: 8, 5: 16, 6: 35}
MAX_BOX = max(INTERVALS)


def next_box(box: int, correct: bool) -> int:
    if not correct:
        return 1
    return min(box + 1, MAX_BOX)


def next_due(box: int, today: date) -> date:
    return today + timedelta(days=INTERVALS[box])
