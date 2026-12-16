"""Import a Telegram Desktop chat export (HTML) of the learner's French class.

Telegram Desktop → ⋮ → Export chat history → format HTML produces a folder with
``messages.html`` (plus ``messages2.html`` … for long chats), ``photos/``,
``files/``, ``voice_messages/`` … This module reads it **locally** and indexes
every post by class session, textbook page and exercise number, so the teacher
can pull up exactly what the class did (instructions, exercise photos, answer
keys, audio explanations) at a given point.

Nothing is copied or uploaded: the index stores the text and the paths of the
files inside the learner's own export folder, in the learner's own database.
"""

from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Any

_FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

_ORDINAL_UNITS = {
    "اول": 1, "یکم": 1, "دوم": 2, "سوم": 3, "چهارم": 4, "پنجم": 5, "ششم": 6, "هفتم": 7, "هشتم": 8, "نهم": 9,
}
_ORDINAL_TEENS = {
    "دهم": 10, "یازدهم": 11, "دوازدهم": 12, "سیزدهم": 13, "چهاردهم": 14, "پانزدهم": 15, "شانزدهم": 16,
    "هفدهم": 17, "هجدهم": 18, "هیجدهم": 18, "نوزدهم": 19, "بیستم": 20, "سی‌ام": 30, "سیم": 30, "سی_ام": 30,
}
_TENS = {"بیست": 20, "سی": 30, "چهل": 40}


def persian_ordinal(word: str) -> int | None:
    """'اول' → 1, 'بیست_و_سوم' → 23, '12' → 12."""
    w = word.translate(_FA_DIGITS).strip().strip("_")
    if w.isdigit():
        return int(w)
    if w in _ORDINAL_UNITS:
        return _ORDINAL_UNITS[w]
    if w in _ORDINAL_TEENS:
        return _ORDINAL_TEENS[w]
    parts = re.split(r"(?:_|\s|\u200c)و(?:_|\s|\u200c)", w)
    if len(parts) == 2 and parts[0] in _TENS:
        unit = _ORDINAL_UNITS.get(parts[1]) or {"یکم": 1}.get(parts[1])
        if unit:
            return _TENS[parts[0]] + unit
    return None


_SESSION = re.compile(r"#(?:جلسه|session|séance)_?\s*([^\s#]+)", re.I)
_PAGE = re.compile(r"(?:صفحه|صفحات|page|p\.?)\s*(\d{1,3})", re.I)
_PAGES = re.compile(r"(?:صفحه|صفحات|page)\s*(\d{1,3})\s*(?:و|تا|-|–|&)\s*(\d{1,3})", re.I)
_EXERCISES = re.compile(r"(?:تمرین(?:ات)?(?:\s*شماره)?|exercices?|ex\.?)\s*((?:\d{1,2}\s*(?:،|,|و|تا|-|–|&)?\s*)+)", re.I)
_WORKBOOK = re.compile(r"cahier|کتاب حل تمرین", re.I)
_WB_UNIT = re.compile(r"(?:یونیت|unité|unit)\s*(\d{1,2})", re.I)
_ANSWER = re.compile(r"پاسخ|جواب|corrig|solution|answer", re.I)
_FILE_PAGE = re.compile(r"(?:page|p)\s*(\d{1,3})", re.I)
_FILE_EX = re.compile(r"ex(?:ercices?)?\s*(\d{1,2}(?:\s*&\s*\d{1,2})*)", re.I)


def _ints(spec: str) -> list[int]:
    spec = spec.translate(_FA_DIGITS)
    out: list[int] = []
    for a, b in re.findall(r"(\d+)\s*(?:تا|-|–)\s*(\d+)", spec):
        out.extend(range(int(a), int(b) + 1))
    spec = re.sub(r"(\d+)\s*(?:تا|-|–)\s*(\d+)", " ", spec)
    out.extend(int(n) for n in re.findall(r"\d+", spec))
    return sorted(set(out))


def parse_messages_html(text: str) -> list[dict[str, Any]]:
    blocks = re.split(r'(?=<div class="message (?:default|service)[^"]*" id="message-?\d+")', text)
    out: list[dict[str, Any]] = []
    for b in blocks:
        m = re.match(r'<div class="message (default|service)[^"]*" id="message(-?\d+)"', b)
        if not m or m.group(1) == "service":
            continue
        date = re.search(r'class="pull_right date details" title="([^"]+)"', b)
        body = re.search(r'<div class="text">(.*?)</div>', b, re.S)
        t = ""
        if body:
            t = html.unescape(re.sub(r"<[^>]+>", "", body.group(1).replace("<br>", "\n"))).strip()
        photos = sorted({html.unescape(p) for p in re.findall(r'href="(photos/[^"]+)"', b) if not p.endswith("_thumb.jpg")})
        files = sorted(
            {html.unescape(f) for f in re.findall(r'href="((?:files|voice_messages|audio_files|video_files|round_video_messages)/[^"]+)"', b)}
        )
        titles = [html.unescape(x).strip() for x in re.findall(r'<div class="title bold">\s*(.*?)\s*</div>', b, re.S)]
        out.append(
            {"id": int(m.group(2)), "date": date.group(1)[:19] if date else None, "text": t, "photos": photos, "files": files, "titles": titles}
        )
    return out


def classify(msgs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Attach session / page / exercise / role (material, exercise, answer, explanation) and
    kind (text, photo, audio) to each post. Context carries over to the
    following posts (a photo or audio usually belongs to the instruction posted just before)."""
    session: int | None = None
    ctx: dict[str, Any] = {"page": None, "exercises": [], "workbook_unit": None, "kind": "material"}
    out = []
    for msg in msgs:
        t = msg["text"].replace("👉", " ").translate(_FA_DIGITS)
        s = _SESSION.search(t)
        if s and not re.search(r"فهرست|list", t):  # skip "table of sessions" posts
            n = persian_ordinal(s.group(1))
            if n:
                session = n
                ctx = {"page": None, "exercises": [], "workbook_unit": None, "kind": "material"}
        name = " ".join(msg["titles"] + [Path(f).stem for f in msg["files"]])
        page = ex = None
        if t:
            pm = _PAGES.search(t) or _PAGE.search(t)
            page = int(pm.group(1)) if pm else None
            em = _EXERCISES.search(t)
            ex = _ints(em.group(1)) if em else None
            wb = _WORKBOOK.search(t)
            wu = _WB_UNIT.search(t)
            if page or ex or wb:
                ctx = {
                    "page": page if not wb else None,
                    "exercises": ex or [],
                    "workbook_unit": int(wu.group(1)) if (wb and wu) else None,
                    "kind": "answer" if _ANSWER.search(t) else "exercise",
                }
            elif re.search(r"توضیح|explication", t):
                ctx = dict(ctx, kind="explanation")
        elif name:
            fp, fe = _FILE_PAGE.search(name), _FILE_EX.search(name)
            if fp:
                ctx = dict(ctx, page=int(fp.group(1)))
            if fe:
                ctx = dict(ctx, exercises=_ints(fe.group(1).replace("&", ",")))
        out.append(
            dict(
                msg,
                session=session,
                page=ctx["page"],
                exercises=ctx["exercises"],
                workbook_unit=ctx["workbook_unit"],
                role=ctx["kind"],
                kind="audio" if msg["files"] else "photo" if msg["photos"] else "text" if t else "other",
            )
        )
    return out


def read_export(folder: str | Path) -> list[dict[str, Any]]:
    folder = Path(folder).expanduser()
    pages = sorted(folder.glob("messages*.html"), key=lambda p: int(re.sub(r"\D", "", p.stem) or 0))
    if not pages:
        raise FileNotFoundError(f"No messages.html in {folder}. Export the chat as HTML from Telegram Desktop.")
    msgs: list[dict[str, Any]] = []
    for p in pages:
        msgs.extend(parse_messages_html(p.read_text(encoding="utf-8")))
    return classify(msgs)


def chat_title(folder: str | Path) -> str:
    p = Path(folder).expanduser() / "messages.html"
    m = re.search(r'<div class="text bold">\s*(.*?)\s*</div>', p.read_text(encoding="utf-8"), re.S)
    return html.unescape(m.group(1)).strip() if m else Path(folder).name
