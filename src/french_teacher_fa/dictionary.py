"""Look a word up in the French Wiktionary (Wiktionnaire): pronunciation, gender, definitions.

No API key is needed. Network errors are returned as a message, never raised,
so the teacher can fall back to its own web search.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API = "https://fr.wiktionary.org/w/api.php"
USER_AGENT = "french-teacher-fa/0.1 (MCP server; https://github.com/pezhmanlamei/French)"

_FR_SECTION = re.compile(r"^==\s*\{\{langue\|fr\}\}\s*==\s*$", re.M)
_NEXT_LANG = re.compile(r"^==\s*\{\{langue\|", re.M)
_POS_HEADER = re.compile(r"^===\s*\{\{S\|([^|}]+)\|fr[^}]*\}\}\s*===\s*$", re.M)
_PRON = re.compile(r"\{\{pron\|([^|}]+)\|fr\}\}")
_GENDER = re.compile(r"\{\{(m|f|mf|n|m\s*f)\}\}")


def _clean(text: str) -> str:
    """Turn a line of wikitext into plain text (good enough for definitions)."""
    t = text
    t = re.sub(r"<ref[^>]*>.*?</ref>", "", t, flags=re.S)
    t = re.sub(r"<[^>]+>", "", t)
    # Labels such as {{familier|fr}} -> (familier)
    t = re.sub(r"\{\{(lien|l)\|([^|}]+)[^}]*\}\}", r"\2", t)
    t = re.sub(r"\{\{([^|{}]+)\|fr\}\}", r"(\1)", t)
    t = re.sub(r"\{\{[^{}]*\}\}", "", t)
    t = re.sub(r"\[\[[^\]|]*\|([^\]]+)\]\]", r"\1", t)
    t = re.sub(r"\[\[([^\]]+)\]\]", r"\1", t)
    t = t.replace("'''", "").replace("''", "")
    return re.sub(r"\s+", " ", t).strip(" :")


def parse_wikitext(word: str, wikitext: str, max_definitions: int = 6) -> dict[str, Any]:
    m = _FR_SECTION.search(wikitext)
    if not m:
        return {"word": word, "found": False}
    rest = wikitext[m.end():]
    nxt = _NEXT_LANG.search(rest)
    section = rest[: nxt.start()] if nxt else rest

    entries = []
    headers = list(_POS_HEADER.finditer(section))
    for i, h in enumerate(headers):
        body = section[h.end(): headers[i + 1].start() if i + 1 < len(headers) else len(section)]
        # Stop at the next sub-section (=== or ====) such as translations or synonyms.
        body = re.split(r"^={3,}", body, maxsplit=1, flags=re.M)[0]
        head_line = next((ln for ln in body.splitlines() if ln.startswith("'''")), "")
        pron = _PRON.search(head_line) or _PRON.search(body)
        gender = _GENDER.search(head_line)
        definitions = []
        examples = []
        for ln in body.splitlines():
            if ln.startswith("# ") or (ln.startswith("#") and len(ln) > 1 and ln[1] not in "*:#"):
                d = _clean(ln.lstrip("#"))
                if d:
                    definitions.append(d)
            elif ln.startswith("#*") and len(examples) < 2:
                ex = re.search(r"\{\{exemple\|([^|}]+)", ln)
                e = _clean(ex.group(1) if ex else ln.lstrip("#*:"))
                if e:
                    examples.append(e)
        if definitions:
            entries.append(
                {
                    "part_of_speech": h.group(1).strip(),
                    "ipa": f"/{pron.group(1)}/" if pron else None,
                    "gender": {"m": "masculin", "f": "féminin", "mf": "masculin et féminin"}.get(
                        gender.group(1).replace(" ", "") if gender else "", None
                    ),
                    "definitions_fr": definitions[:max_definitions],
                    "examples_fr": examples,
                }
            )
    return {
        "word": word,
        "found": bool(entries),
        "entries": entries,
        "source": f"https://fr.wiktionary.org/wiki/{urllib.parse.quote(word.replace(' ', '_'))}",
    }


def fetch_wikitext(word: str, timeout: float = 10.0) -> str | None:
    params = urllib.parse.urlencode(
        {"action": "parse", "page": word, "prop": "wikitext", "format": "json", "formatversion": "2", "redirects": "1"}
    )
    req = urllib.request.Request(f"{API}?{params}", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - fixed https URL
        data = json.loads(resp.read().decode("utf-8"))
    if "error" in data:
        return None
    return data.get("parse", {}).get("wikitext")


def lookup(word: str) -> dict[str, Any]:
    word = word.strip()
    candidates = [word] if word == word.lower() else [word, word.lower()]
    try:
        for w in candidates:
            text = fetch_wikitext(w)
            if text:
                result = parse_wikitext(w, text)
                if result["found"]:
                    return result
        return {"word": word, "found": False, "message": "Not found in Wiktionnaire. Try the infinitive / masculine singular form."}
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        return {"word": word, "found": False, "message": f"Wiktionnaire could not be reached ({exc}). Use web search instead."}
