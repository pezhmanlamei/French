"""The standalone skill: complete, in sync with the lesson library, and uploadable."""

import subprocess
import sys
import unicodedata
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/french-teacher-fa"


def _bad_chars(text: str) -> set[str]:
    return {hex(ord(c)) for c in text if c not in "\n" and unicodedata.category(c) in ("Cf", "Cc", "Co", "Cn")}


def test_skill_is_in_sync_with_lessons_and_zip():
    r = subprocess.run([sys.executable, str(ROOT / "scripts/build_skill.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_skill_text_is_clean():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert text.startswith("---\nname: french-teacher-fa\ndescription: ")
    assert len(text.encode()) < 48_000
    assert not _bad_chars(text)
    assert "sessions/NN.md" in text


def test_every_session_has_its_full_plan():
    files = sorted((SKILL / "sessions").glob("*.md"))
    assert [f.stem for f in files] == [f"{n:02d}" for n in range(1, 25)]
    for f in files:
        text = f.read_text(encoding="utf-8")
        assert not _bad_chars(text), f.name
        for heading in ("## توضیح", "## واژه ها", "## تمرین ها", "answer:"):
            assert heading in text, (f.name, heading)
    with zipfile.ZipFile(ROOT / "skills/french-teacher-fa-skill.zip") as z:
        names = set(z.namelist())
    assert "french-teacher-fa/SKILL.md" in names and "french-teacher-fa/sessions/04.md" in names
