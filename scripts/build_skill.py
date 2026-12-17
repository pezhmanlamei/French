"""Build the standalone skill: one full lesson file per session, and the upload zip.

    python scripts/build_skill.py          # write skills/french-teacher-fa/sessions/*.md and the zip
    python scripts/build_skill.py --check  # exit 1 if anything is out of date

The session files are rendered from the lesson library (src/french_teacher_fa/lessons/*.json), so
the skill teaches exactly the same lessons as the connector. Zero-width non-joiners (Persian
half-spaces) become plain spaces, because Claude's skill upload refuses invisible characters.
"""

from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LESSONS = ROOT / "src/french_teacher_fa/lessons"
SKILL = ROOT / "skills/french-teacher-fa"
ZIP = ROOT / "skills/french-teacher-fa-skill.zip"

TYPE_FA = {
    "multiple_choice": "انتخابی",
    "fill_in_blank": "جای خالی",
    "conjugation": "صرف فعل",
    "translation_fa_to_fr": "ترجمه فارسی به فرانسه",
    "translation_fr_to_fa": "ترجمه فرانسه به فارسی",
    "word_order": "مرتب کردن جمله",
    "matching": "وصل کردن",
    "dictation": "دیکته",
    "free_writing": "نوشتن آزاد",
    "speaking": "گفتن",
    "listening": "شنیدن",
    "true_false": "درست / غلط",
    "transformation": "تبدیل جمله",
}


HOW_FA = {
    "listen_repeat": "بشنو، آهسته، تکرار کن",
    "vocab": "واژه ها یکی یکی",
    "grammar": "نکتهٔ دستوری",
    "note": "نکتهٔ معلم",
    "book": "تمرین کتاب",
    "practice": "تمرین گفتگو",
}


HOW_DEFAULT_FA = {
    "book": "اگر شاگرد کتاب را دارد، این تمرین ها را حل کند و جواب ها را یکی یکی بفرستد تا تصحیح کنی؛ "
    "اگر ندارد، از هر تمرین ۳ تا ۵ مورد هم نوعش بساز و یکی یکی بپرس.",
}


def clean(text: str) -> str:
    # The ezafe "ه‌ی" is written "هٔ" (no invisible character); other half-spaces become spaces.
    text = text.replace("\u0647\u200c\u06cc ", "\u0647\u0654 ")
    return text.replace("\u200c", " ").replace("\u200f", "").replace("\u200e", "")


def term_sessions() -> dict[int, dict]:
    sys.path.insert(0, str(ROOT / "src"))
    from french_teacher_fa.curriculum import A1_TERM_SESSIONS

    return {s["session"]: s for s in A1_TERM_SESSIONS}


def render(plan: dict, term: dict | None) -> str:
    n = plan["class_session"]
    out = [f"# جلسه {n}: {plan['title']}", ""]
    meta = f"Unit {plan['unit']} · {plan['stage']}"
    if term:
        meta += f" · Café Crème 1 pages {term['pages']} · class topics: {'; '.join(term['topics'])}"
    out += [meta, "", "This is the teacher's full script for the session. Reveal it step by step in the dialogue; cover all of it, following the class order below.", ""]
    if plan.get("class_flow"):
        out += [
            "## روند کلاس (اصل جلسه؛ به همین ترتیب، قدم به قدم درس بده)",
            "",
            "This is the order of the real class session. Teach these steps in this order, one small turn at a time.",
            "",
        ]
        for i, step in enumerate(plan["class_flow"], 1):
            label = HOW_FA.get(step.get("how", ""), "")
            out.append(f"### قدم {i}: {step['title']}" + (f" ({label})" if label else ""))
            out.append(step["teach_fa"].strip() or HOW_DEFAULT_FA.get(step.get("how", ""), ""))
            out += [f"- {line}" for line in step.get("fr", [])]
            out.append("")
        out += ["---", "", "Supplementary material for this session: use what fits the steps above, never instead of them.", ""]
    out += ["## اهداف", *[f"- {o}" for o in plan["objectives_fa"]], ""]
    out += ["## دستور زبان", *[f"- {g}" for g in plan["grammar_points"]], ""]
    out += ["## توضیح (برای تدریس قدم به قدم)", plan["explanation_fa"].strip(), ""]
    out += ["## مثال ها", *[f"- **{e['fr']}** = {e['fa']}" for e in plan["examples"]], ""]
    out += ["## دام های رایج فارسی زبان ها", *[f"- {p}" for p in plan["pitfalls_fa"]], ""]
    if plan.get("culture_fa"):
        out += ["## فرهنگ", plan["culture_fa"].strip(), ""]
    out += ["## واژه ها (همه را درس بدهید)", "", "| Français | IPA | فارسی | نکته / مثال |", "|---|---|---|---|"]
    for v in plan["vocabulary"]:
        word = v["french"] + (f" ({v['gender']})" if v.get("gender") else "")
        extra = "; ".join(
            x for x in [v.get("notes"), (f"{v['example_fr']} = {v.get('example_fa', '')}" if v.get("example_fr") else None)] if x
        )
        out.append(f"| {word} | {v.get('ipa') or ''} | {v['persian']} | {extra} |")
    out.append("")
    out += ["## سؤال های گفتگو", *[f"- {q}" for q in plan["conversation_fr"]], ""]
    out += ["## تمرین تلفظ (بگویید، آهسته تکرار کنید، از شاگرد بخواهید تکرار کند)", *[f"- {s}" for s in plan["speaking_practice"]], ""]
    out += ["## تمرین ها (یکی یکی بپرسید؛ جواب ها فقط برای معلم است)", ""]
    for i, e in enumerate(plan["exercises"], 1):
        line = f"{i}. [{TYPE_FA.get(e['type'], e['type'])}] {e['instructions_fa']}"
        if e["type"] == "dictation" and e.get("audio_text"):
            line += f" — read aloud twice, slowly: «{e['audio_text']}»"
        else:
            line += f" — {e['prompt']}"
        out.append(line)
        if e.get("options"):
            out.append(f"   - options: {' / '.join(e['options'])}")
        if e.get("answers"):
            out.append(f"   - answer: {' | '.join(e['answers'])}")
        elif e.get("open_ended") or e["type"] in ("free_writing", "speaking"):
            out.append("   - answer: open; judge it and correct one thing at a time")
        if e.get("explanation_fa"):
            out.append(f"   - why: {e['explanation_fa']}")
    out.append("")
    if plan.get("references"):
        out += ["## منابع", *[f"- {r}" for r in plan["references"]], ""]
    return clean("\n".join(out))


def build() -> dict[str, bytes]:
    """Every file of the skill folder, as it should be (path relative to skills/)."""
    terms = term_sessions()
    files: dict[str, bytes] = {"french-teacher-fa/SKILL.md": (SKILL / "SKILL.md").read_bytes().replace(b"\r\n", b"\n")}
    for f in sorted(LESSONS.glob("*.json")):
        plan = json.loads(f.read_text(encoding="utf-8"))
        n = plan["class_session"]
        files[f"french-teacher-fa/sessions/{n:02d}.md"] = render(plan, terms.get(n)).encode()
    return files


def zip_bytes(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, files[name])
    return buf.getvalue()


def main() -> int:
    files = build()
    if "--check" in sys.argv:
        stale = [n for n, b in files.items() if (ROOT / "skills" / n).read_bytes().replace(b"\r\n", b"\n") != b]
        with zipfile.ZipFile(ZIP) as z:
            in_zip = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
        if in_zip != files:
            stale.append(ZIP.name)
        if stale:
            print("Out of date, run: python scripts/build_skill.py\n  " + "\n  ".join(stale))
            return 1
        print("skill up to date")
        return 0
    for name, data in files.items():
        p = ROOT / "skills" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    ZIP.write_bytes(zip_bytes(files))
    print(f"wrote {len(files)} files and {ZIP.relative_to(ROOT)} ({ZIP.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
