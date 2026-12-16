"""Automatic checking of short French answers.

The checker is deliberately forgiving about things that are not French
mistakes (capitals, extra spaces, curly vs straight apostrophes, a final full
stop) and strict about real ones. A missing or wrong accent is reported as its
own verdict, ``accent_error``, so the teacher can point it out kindly instead of
marking the whole answer wrong.
"""

from __future__ import annotations

import re
import unicodedata

_APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "`": "'", "´": "'", "ʼ": "'"})
_TRAILING = re.compile(r"[\s.!?…;:,]+$")
_SPACES = re.compile(r"\s+")
# French puts a space before ! ? ; : and inside « » - ignore those differences.
_SPACE_BEFORE_PUNCT = re.compile(r"\s+([!?;:»])")
_SPACE_AFTER_GUILLEMET = re.compile(r"(«)\s+")


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFC", text).translate(_APOSTROPHES).replace(" ", " ").replace(" ", " ")
    t = t.strip().lower()
    t = _SPACE_BEFORE_PUNCT.sub(r"\1", t)
    t = _SPACE_AFTER_GUILLEMET.sub(r"\1", t)
    t = _SPACES.sub(" ", t)
    t = t.replace(" ' ", "'").replace("' ", "'")
    return _TRAILING.sub("", t)


def strip_accents(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(c for c in decomposed if unicodedata.category(c) != "Mn").replace("œ", "oe").replace("æ", "ae")


def grade(given: str, accepted: list[str]) -> str:
    """Return ``correct``, ``accent_error`` or ``wrong``."""
    g = normalize(given)
    options = [normalize(a) for a in accepted if a and a.strip()]
    if not options:
        return "wrong"
    if g in options:
        return "correct"
    if strip_accents(g) in {strip_accents(o) for o in options}:
        return "accent_error"
    return "wrong"
