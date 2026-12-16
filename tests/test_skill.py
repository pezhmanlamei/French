"""The downloadable skill zip must match the skill in the repository and be uploadable."""

import unicodedata
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_skill_zip_matches_source():
    src = (ROOT / "skills/french-teacher-fa/SKILL.md").read_bytes()
    with zipfile.ZipFile(ROOT / "skills/french-teacher-fa-skill.zip") as z:
        assert z.read("french-teacher-fa/SKILL.md") == src, "Rebuild the zip: cd skills && zip -r french-teacher-fa-skill.zip french-teacher-fa"


def test_skill_text_is_clean():
    text = (ROOT / "skills/french-teacher-fa/SKILL.md").read_text(encoding="utf-8")
    assert text.startswith("---\nname: french-teacher-fa\ndescription: ")
    assert len(text.encode()) < 48_000
    bad = {hex(ord(c)) for c in text if c != "\n" and unicodedata.category(c) in ("Cf", "Cc", "Co", "Cn")}
    assert not bad, f"invisible or control characters: {bad}"
    assert text.count("\n**") >= 24  # the 24 sessions
