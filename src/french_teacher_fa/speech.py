"""Voice: the teacher speaks (text-to-speech) and listens (speech-to-text).

Speaking uses Microsoft Edge's neural voices through ``edge-tts`` (free, no key,
needs internet). Audio files are cached in ``<data dir>/audio`` and played on the
learner's computer.

Listening is optional (``pip install "french-teacher-fa[voice]"``): it records
from the microphone with ``sounddevice`` (or reads an audio file such as a
Telegram voice note) and transcribes it offline with ``faster-whisper``. The
transcript is compared word by word with the sentence the learner was asked to
say, and words the recogniser was unsure about are flagged as possible
pronunciation problems.
"""

from __future__ import annotations

import difflib
import hashlib
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from typing import Any

from .store import default_data_dir

VOICES = {
    "fr": os.environ.get("FRENCH_TEACHER_VOICE_FR", "fr-FR-DeniseNeural"),
    "fa": os.environ.get("FRENCH_TEACHER_VOICE_FA", "fa-IR-DilaraNeural"),
}
ALT_VOICES = {"fr": "fr-FR-HenriNeural", "fa": "fa-IR-FaridNeural"}
SAMPLE_RATE = 16_000


def audio_dir() -> Path:
    d = default_data_dir() / "audio"
    d.mkdir(parents=True, exist_ok=True)
    return d


def autoplay_enabled() -> bool:
    return os.environ.get("FRENCH_TEACHER_AUTOPLAY", "1") not in {"0", "false", "no"}


def play_file(path: Path) -> bool:
    """Open the audio with the computer's default player. Returns False if that is not possible."""
    try:
        if sys.platform.startswith("win"):
            os.startfile(str(path))  # type: ignore[attr-defined]  # noqa: S606
        elif sys.platform == "darwin":
            subprocess.Popen(["afplay", str(path)])  # noqa: S603, S607
        else:
            subprocess.Popen(["xdg-open", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # noqa: S603, S607
        return True
    except OSError:
        return False


async def synthesize(text: str, lang: str = "fr", slow: bool = False, voice: str | None = None) -> Path:
    import edge_tts

    voice = voice or VOICES[lang]
    rate = "-30%" if slow else "+0%"
    key = hashlib.sha1(f"{voice}|{rate}|{text}".encode()).hexdigest()[:16]
    path = audio_dir() / f"{lang}-{key}.mp3"
    if not path.exists() or path.stat().st_size == 0:
        tmp = path.with_suffix(".part")
        await edge_tts.Communicate(text, voice, rate=rate).save(str(tmp))
        tmp.replace(path)
    return path


def _silence(seconds: float) -> bytes:
    """Silent MP3 frames in the same format as the neural voices (24 kHz mono), 0.5 s per chunk."""
    from importlib import resources

    chunk = resources.files("french_teacher_fa").joinpath("silence_500ms.mp3").read_bytes()
    return chunk * max(1, round(seconds / 0.5))


def drill_lines(text: str) -> list[str]:
    """One phrase per line (or per sentence when the text is a single line)."""
    lines = [ln.strip(" -•\t") for ln in text.splitlines() if ln.strip(" -•\t")]
    if len(lines) == 1:
        lines = [p.strip() for p in re.split(r"(?<=[.!?])\s+", lines[0]) if p.strip()]
    return lines


async def repeat_after_me(text: str, lang: str = "fr", voice: str | None = None) -> tuple[Path, list[str]]:
    """The class's listen-and-repeat drill: each phrase at normal speed, then slowly, then a pause
    long enough for the learner to say it aloud. Returns one MP3 for the whole drill."""
    lines = drill_lines(text)
    key = hashlib.sha1(f"drill|{voice or VOICES[lang]}|{'|'.join(lines)}".encode()).hexdigest()[:16]
    path = audio_dir() / f"{lang}-drill-{key}.mp3"
    if path.exists() and path.stat().st_size > 0:
        return path, lines
    out = bytearray()
    for line in lines:
        normal = await synthesize(line, lang=lang, voice=voice)
        slow = await synthesize(line, lang=lang, slow=True, voice=voice)
        out += normal.read_bytes() + _silence(0.5) + slow.read_bytes()
        out += _silence(2.0 + 0.3 * len(line.split()))  # time to repeat
    tmp = path.with_suffix(".part")
    tmp.write_bytes(bytes(out))
    tmp.replace(path)
    return path, lines


# ------------------------------------------------------------------ listening
_WORD = re.compile(r"[a-zàâäçéèêëîïôöùûüÿœæ]+(?:['’-][a-zàâäçéèêëîïôöùûüÿœæ]+)*", re.I)


def words(text: str) -> list[str]:
    t = unicodedata.normalize("NFC", text).replace("’", "'").lower()
    out: list[str] = []
    for w in _WORD.findall(t):
        # split élisions so "m'appelle" ≈ "m' appelle" either way
        out.extend(p for p in re.split(r"(?<=')", w) if p)
    return out


def compare(expected: str, heard: str) -> dict[str, Any]:
    exp, got = words(expected), words(heard)
    sm = difflib.SequenceMatcher(a=exp, b=got, autojunk=False)
    missing: list[str] = []
    wrong: list[dict[str, str]] = []
    extra: list[str] = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "delete":
            missing.extend(exp[i1:i2])
        elif op == "insert":
            extra.extend(got[j1:j2])
        elif op == "replace":
            wrong.append({"expected": " ".join(exp[i1:i2]), "heard": " ".join(got[j1:j2])})
    matched = sum(b.size for b in sm.get_matching_blocks())
    return {
        "expected_words": len(exp),
        "matched_words": matched,
        "match_percent": round(100 * matched / len(exp), 1) if exp else None,
        "missing": missing,
        "wrong": wrong,
        "extra": extra,
    }


def voice_available() -> tuple[bool, str]:
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        return False, 'Listening is not installed. Run: pip install "french-teacher-fa[voice]" (or uvx --from "french-teacher-fa[voice] @ git+…").'
    return True, ""


_model_cache: dict[str, Any] = {}


def _model():
    from faster_whisper import WhisperModel

    name = os.environ.get("FRENCH_TEACHER_WHISPER_MODEL", "small")
    if name not in _model_cache:
        _model_cache[name] = WhisperModel(name, device="cpu", compute_type="int8")
    return _model_cache[name]


def record(seconds: float):
    import numpy as np
    import sounddevice as sd

    audio = sd.rec(int(seconds * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype="float32")
    sd.wait()
    return np.squeeze(audio)


def transcribe(source: Any, language: str = "fr") -> dict[str, Any]:
    """``source`` is a file path or a float32 mono 16 kHz numpy array."""
    segments, _info = _model().transcribe(
        source, language=language, beam_size=5, word_timestamps=True, condition_on_previous_text=False, vad_filter=True
    )
    text_parts: list[str] = []
    unsure: list[dict[str, Any]] = []
    for seg in segments:
        text_parts.append(seg.text.strip())
        for w in seg.words or []:
            if w.probability < 0.6:
                unsure.append({"word": w.word.strip(), "confidence": round(w.probability, 2)})
    return {"heard": " ".join(text_parts).strip(), "unclear_words": unsure}
