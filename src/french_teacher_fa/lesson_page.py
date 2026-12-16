"""An interactive lesson page: one self-contained HTML file built from a lesson plan.

The page is the class in the browser, as the learner's teacher would run it: the explanation in
Persian, a play button and a slow button beside every French word and sentence, a "say it" button
that listens to the learner and marks which words were understood, and the exercises answered and
checked in place (accent-aware, with the Persian explanation). Nothing to download.

Audio: pass ``audio`` (French text -> data: URI of an MP3) to embed the teacher's neural voice;
anything missing falls back to the browser's own French voice (speechSynthesis).
Listening: Claude's ``dictation`` page capability when the page is a Claude artifact, otherwise the
browser's speech recognition (Chrome / Edge) in French. Without either, the learner types.
"""

from __future__ import annotations

import html
import json
import re
from typing import Any

# ------------------------------------------------------------------ text helpers


def speakable(fr: str) -> str:
    """The French to say aloud for a vocabulary entry or example: no ellipses, dashes or slashes."""
    t = fr.replace("…", "").replace("—", "").replace("–", "")
    t = re.sub(r"\s*/\s*", ", ", t)
    t = re.sub(r"\(([^)]*)\)", "", t)  # enchanté(e) -> enchanté
    return re.sub(r"\s+", " ", t).strip(" ,")


def phrases(plan: dict[str, Any]) -> list[str]:
    """Every French string the page can play, in page order, without duplicates."""
    out: list[str] = []
    for v in plan.get("vocabulary", []):
        out.append(speakable(v["french"]))
        if v.get("example_fr"):
            out.append(speakable(v["example_fr"]))
    out += [speakable(e["fr"]) for e in plan.get("examples", [])]
    out += [speakable(s) for s in plan.get("speaking_practice", [])]
    out += [speakable(s) for s in plan.get("conversation_fr", [])]
    out += [e["audio_text"] for e in plan.get("exercises", []) if e.get("audio_text")]
    seen: set[str] = set()
    return [p for p in out if p and not (p in seen or seen.add(p))]


def _inline(t: str) -> str:
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![*\w])\*(?!\s)(.+?)\*(?!\w)", r"<i>\1</i>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    return t


def markdown(md: str) -> str:
    """The small Markdown subset used in lesson plans: ### headings, lists, tables, bold, code blocks."""
    out: list[str] = []
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip():
            i += 1
            continue
        if ln.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append('<pre dir="ltr">' + html.escape("\n".join(lines[i + 1 : j])) + "</pre>")
            i = j + 1
            continue
        m = re.match(r"(#{1,6})\s+(.*)", ln)
        if m:
            out.append(f"<h4>{_inline(m.group(2))}</h4>")
            i += 1
            continue
        if ln.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                    rows.append(cells)
                i += 1
            head, body = rows[0], rows[1:]
            out.append(
                '<div class="scroll"><table><thead><tr>'
                + "".join(f"<th>{_inline(c)}</th>" for c in head)
                + "</tr></thead><tbody>"
                + "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in body)
                + "</tbody></table></div>"
            )
            continue
        if re.match(r"\s*([-*•]|\d+\.)\s+", ln):
            items = []
            while i < len(lines) and re.match(r"\s*([-*•]|\d+\.)\s+", lines[i]):
                items.append(re.sub(r"\s*([-*•]|\d+\.)\s+", "", lines[i], count=1))
                i += 1
            out.append("<ul>" + "".join(f"<li>{_inline(x)}</li>" for x in items) + "</ul>")
            continue
        para = [ln]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"(#|\||```|\s*([-*•]|\d+\.)\s)", lines[i]):
            para.append(lines[i].rstrip())
            i += 1
        out.append("<p>" + _inline(" ".join(para)) + "</p>")
    return "\n".join(out)


# ------------------------------------------------------------------ page

CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fbfaf7,#11151c);--card:light-dark(#fff,#19202b);--ink:light-dark(#18202c,#e9edf3);
--mute:light-dark(#5b6575,#9aa6b8);--blue:light-dark(#1f47b8,#8fb0ff);--red:light-dark(#d62839,#ff7b86);--line:light-dark(#e4e1da,#2a3342);
--ok:light-dark(#127a3c,#5fd38d);--warn:light-dark(#a15c00,#ffb44d);--bad:light-dark(#b3261e,#ff8a80)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16.5px/1.8 Vazirmatn,Tahoma,system-ui,sans-serif;overflow-x:clip}
.fr,[lang=fr]{font-family:Literata,Georgia,serif;direction:ltr;unicode-bidi:isolate}
header{background:var(--blue);color:#fff;padding:28px 16px 22px}
header .in,main{max-width:900px;margin:0 auto}
header small{opacity:.85}header h1{margin:4px 0 6px;font-size:clamp(28px,5vw,44px);line-height:1.1}
header ul{margin:8px 0 0;padding-inline-start:20px;opacity:.95}
.flag{height:6px;background:linear-gradient(90deg,var(--blue) 0 33%,#fff 33% 66%,var(--red) 66%)}
main{padding:8px 16px 60px}
section{margin-top:28px}h2{font-size:24px;margin:0 0 10px;color:var(--blue)}h4{font-size:19px;margin:22px 0 6px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;margin:8px 0}th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:start;vertical-align:top}
pre{background:var(--card);border:1px solid var(--line);padding:10px;border-radius:10px;overflow-x:auto}
code{background:light-dark(#eef1f7,#232b39);padding:0 4px;border-radius:4px}
.row{display:grid;grid-template-columns:auto minmax(0,1fr);gap:10px;align-items:center;padding:10px 0;border-bottom:1px solid var(--line)}
.row:last-child{border:0}.btns{display:flex;gap:6px}
.w{font-size:19px}.ipa{color:var(--mute);font-size:14px;direction:ltr;unicode-bidi:isolate}.fa{color:var(--mute)}
button{font:inherit;cursor:pointer;border-radius:10px;border:1px solid var(--line);background:var(--card);color:var(--ink);min-height:40px;min-width:40px;padding:0 10px}
button:hover{border-color:var(--blue)}button:focus-visible,input:focus-visible{outline:3px solid var(--blue);outline-offset:2px}
button.say{color:var(--red)}button.on{background:var(--red);color:#fff}
.heard{font-size:14px;margin-top:4px}.heard .g{color:var(--ok);font-weight:700}.heard .x{color:var(--bad);text-decoration:underline}
.ex{margin:12px 0}.ex .q{font-weight:700}.ex .p{font-size:18px;margin:4px 0 8px}
input[type=text],textarea{font:17px/1.5 Literata,Georgia,serif;width:100%;padding:8px 10px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--ink);direction:ltr}
.opts{display:flex;flex-wrap:wrap;gap:8px}.opts button.pick{border-color:var(--blue);background:light-dark(#e8eefc,#22304d)}
.fb{margin-top:8px;padding:8px 10px;border-radius:10px;display:none}.fb.show{display:block}
.fb.ok{background:light-dark(#e7f6ec,#163322)}.fb.near{background:light-dark(#fff3e0,#3a2a12)}.fb.no{background:light-dark(#fdecea,#3a1a1a)}
.bar{position:sticky;bottom:0;background:var(--card);border-top:1px solid var(--line);padding:10px 16px;display:flex;gap:10px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.score{font-weight:700}a{overflow-wrap:anywhere}.note{color:var(--mute);font-size:14px}
.dlg p{margin:6px 0}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
"""

JS = r"""
function ftfaInit(env){
env = env || {};
const AUDIO = JSON.parse(document.getElementById('audio').textContent);
const EX = JSON.parse(document.getElementById('exercises').textContent);
const KEY = 'ftfa:' + document.getElementById('lesson').dataset.plan;
let cur = null;
function frVoice(){ try{ return speechSynthesis.getVoices().find(v => /^fr/i.test(v.lang)); }catch(e){ return null; } }
function play(text, slow){
  if (env.play) return env.play(text, slow);
  if (cur){ cur.pause(); cur = null; }
  try{ speechSynthesis.cancel(); }catch(e){}
  const src = AUDIO[text];
  if (src){
    const a = new Audio(src); a.playbackRate = slow ? 0.72 : 1; a.preservesPitch = true; cur = a;
    a.play().catch(() => {}); return;
  }
  try{
    const u = new SpeechSynthesisUtterance(text); u.lang = 'fr-FR'; u.rate = slow ? 0.65 : 0.95;
    const v = frVoice(); if (v) u.voice = v; speechSynthesis.speak(u);
  }catch(e){}
}
const norm = s => s.normalize('NFC').toLowerCase().replace(/[’‘`]/g, "'").replace(/[«»"“”]/g, '')
  .replace(/\s+([?!:;.,])/g, '$1').replace(/[.!?,;:]+/g, ' ').replace(/\s+/g, ' ').trim();
const bare = s => norm(s).normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/-/g, ' ').replace(/\s+/g, ' ');
const words = s => bare(s).replace(/'/g, "' ").split(/[\s-]+/).filter(Boolean);

/* ---- listening: Claude dictation in an artifact, else the browser's recogniser ---- */
let dict = null;
if (!env.listen && window.claude && claude.use) claude.use('dictation').then(d => { dict = d; }).catch(() => {});
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
function showHeard(box, expected, heard){
  const got = new Set(words(heard)); const exp = expected.split(/\s+/);
  box.innerHTML = '';
  const lab = document.createElement('div'); lab.textContent = 'شنیدم: ' + (heard || '—'); box.append(lab);
  const line = document.createElement('div'); line.dir = 'ltr'; line.lang = 'fr';
  let ok = 0, n = 0;
  exp.forEach(w => { const ws = words(w); if (!ws.length) return; n++;
    const hit = ws.every(x => got.has(x)); if (hit) ok++;
    const s = document.createElement('span'); s.className = hit ? 'g' : 'x'; s.textContent = w + ' '; line.append(s); });
  box.append(line);
  const v = document.createElement('div');
  v.textContent = n && ok === n ? 'عالی! همه‌ی کلمه‌ها درست شنیده شد.' : 'کلمه‌های قرمز را دوباره گوش کنید و تکرار کنید.';
  box.append(v);
}
function listen(btn, expected){
  const box = btn.closest('.row,.ex').querySelector('.heard');
  if (env.listen){
    btn.classList.add('on'); box.textContent = 'بگویید… (۵ ثانیه)';
    env.listen(expected).then(r => { if (r.error) box.textContent = r.error; else showHeard(box, expected, r.heard || ''); })
      .catch(() => { box.textContent = 'میکروفون در دسترس نیست؛ جمله را بلند بگویید و ادامه دهید.'; })
      .finally(() => btn.classList.remove('on'));
    return;
  }
  if (dict){
    let text = '';
    dict.onPartial(({text: t}) => { box.textContent = '… ' + t; });
    dict.onFinal(({text: t}) => { text += ' ' + t; });
    dict.onState(({state}) => { btn.classList.toggle('on', state === 'listening');
      if (state === 'idle') showHeard(box, expected, text.trim()); });
    dict.start().catch(e => { box.textContent = 'میکروفون در دسترس نیست؛ جمله را بلند بگویید و ادامه دهید.'; });
    setTimeout(() => { try{ dict.stop(); }catch(e){} }, 6000);
    return;
  }
  if (SR){
    const r = new SR(); r.lang = 'fr-FR'; r.interimResults = false; r.maxAlternatives = 1;
    btn.classList.add('on'); box.textContent = 'بگویید…';
    r.onresult = e => showHeard(box, expected, e.results[0][0].transcript);
    r.onerror = () => { box.textContent = 'صدایی شنیده نشد. دوباره امتحان کنید.'; };
    r.onend = () => btn.classList.remove('on');
    r.start(); return;
  }
  box.textContent = 'این مرورگر نمی‌تواند صدا را بشنود. جمله را بلند تکرار کنید (Chrome یا Edge این کار را می‌کنند).';
}
if (window.__ftfaClick) document.removeEventListener('click', window.__ftfaClick);
window.__ftfaClick = e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.play !== undefined) play(b.dataset.play, b.dataset.slow === '1');
  if (b.dataset.listen !== undefined) listen(b, b.dataset.listen);
};
document.addEventListener('click', window.__ftfaClick);

/* ---- exercises ---- */
let saved = {}; try{ saved = JSON.parse(localStorage.getItem(KEY) || '{}'); }catch(e){}
function verdict(ex, ans){
  if (ex.open_ended || !ex.answers.length) return ans.trim() ? 'open' : 'empty';
  if (!ans.trim()) return 'empty';
  const a = norm(ans); if (ex.answers.some(x => norm(x) === a)) return 'ok';
  const b = bare(ans); if (ex.answers.some(x => bare(x) === b)) return 'near';
  return 'no';
}
const MSG = {ok:'درست است ✓', near:'تقریباً درست؛ فقط اکسان یا علامت را دقت کنید.', no:'نه هنوز.', open:'جواب شما ثبت شد. با نمونه مقایسه کنید:', empty:'اول جواب را بنویسید.'};
function check(i){
  const ex = EX[i], card = document.getElementById('ex' + i);
  const ans = ex.options && ex.options.length ? (card.querySelector('.pick')?.dataset.opt || '') : card.querySelector('input,textarea').value;
  const v = verdict(ex, ans); const fb = card.querySelector('.fb');
  fb.className = 'fb show ' + (v === 'ok' ? 'ok' : v === 'near' || v === 'open' ? 'near' : 'no');
  fb.textContent = '';
  const t = document.createElement('div'); t.textContent = MSG[v]; fb.append(t);
  if (v !== 'empty' && v !== 'ok' && ex.answers.length){ const c = document.createElement('div'); c.dir = 'ltr'; c.lang = 'fr'; c.textContent = ex.answers[0]; fb.append(c); }
  if (v !== 'empty' && ex.explanation_fa){ const x = document.createElement('div'); x.textContent = ex.explanation_fa; fb.append(x); }
  saved[i] = {ans, v}; try{ localStorage.setItem(KEY, JSON.stringify(saved)); }catch(e){}
  score();
}
function score(){
  const auto = EX.map((e, i) => [e, i]).filter(([e]) => !e.open_ended && e.answers.length);
  const ok = auto.filter(([, i]) => saved[i] && saved[i].v === 'ok').length;
  const near = auto.filter(([, i]) => saved[i] && saved[i].v === 'near').length;
  document.getElementById('score').textContent = `${ok + near * 0.5} از ${auto.length}`;
}
document.querySelectorAll('#lesson .ex').forEach(card => {
  const i = +card.dataset.i;
  card.querySelectorAll('.opts button').forEach(o => o.addEventListener('click', () => {
    card.querySelectorAll('.opts button').forEach(x => x.classList.remove('pick')); o.classList.add('pick'); }));
  card.querySelector('.check').addEventListener('click', () => check(i));
  const s = saved[i];
  if (s){ const inp = card.querySelector('input,textarea');
    if (inp) inp.value = s.ans; else card.querySelectorAll('.opts button').forEach(o => o.classList.toggle('pick', o.dataset.opt === s.ans));
    check(i); }
});
score();
document.getElementById('copy').addEventListener('click', () => {
  const lines = EX.map((e, i) => `${i + 1}. ${(saved[i] && saved[i].ans) || '—'}`);
  const txt = (document.getElementById('ptitle').textContent) + '\n' + lines.join('\n');
  if (env.send){ env.send('جواب‌های من:\n' + txt).then(() => { document.getElementById('copied').textContent = 'برای معلم فرستاده شد.'; })
    .catch(() => { document.getElementById('copied').textContent = txt; }); return; }
  navigator.clipboard.writeText(txt).then(() => { document.getElementById('copied').textContent = 'کپی شد؛ برای معلم بفرستید.'; })
    .catch(() => { document.getElementById('copied').textContent = txt; });
});
document.getElementById('reset').addEventListener('click', () => {
  saved = {}; try{ localStorage.removeItem(KEY); }catch(e){}
  document.querySelectorAll('#lesson .ex').forEach(c => { c.querySelectorAll('input,textarea').forEach(x => x.value = '');
    c.querySelectorAll('.pick').forEach(x => x.classList.remove('pick')); c.querySelector('.fb').className = 'fb'; });
  score();
});
}
"""


def _short_url(u: str) -> str:
    return re.sub(r"^https?://(www\.)?", "", u)[:70]


def _btns(fr: str, listen: bool = True) -> str:
    a = html.escape(fr)
    b = f'<button data-play="{a}" title="گوش کنید" aria-label="گوش کنید">▶</button>'
    b += f'<button data-play="{a}" data-slow="1" title="آهسته" aria-label="آهسته">🐢</button>'
    if listen:
        b += f'<button class="say" data-listen="{a}" title="شما بگویید" aria-label="شما بگویید">🎤</button>'
    return f'<div class="btns">{b}</div>'


def _exercise(i: int, ex: dict[str, Any]) -> str:
    q = html.escape(ex.get("instructions_fa", ""))
    prompt = ex.get("prompt", "")
    is_fa = bool(re.search(r"[؀-ۿ]", prompt))
    p = f'<div class="p"{"" if is_fa else " lang=fr"}>{html.escape(prompt)}</div>'
    if ex.get("audio_text"):
        p = f'<div class="p">{_btns(ex["audio_text"], listen=False)}</div>'
    if ex.get("options"):
        field = '<div class="opts">' + "".join(
            f'<button lang="fr" data-opt="{html.escape(o)}">{html.escape(o)}</button>' for o in ex["options"]
        ) + "</div>"
    elif ex.get("open_ended") or ex.get("type") == "free_writing":
        field = '<textarea rows="3" lang="fr" spellcheck="false"></textarea>'
    else:
        field = '<input type="text" lang="fr" autocomplete="off" spellcheck="false">'
    speak_row = ""
    if ex.get("type") == "speaking":
        speak_row = '<div class="heard note"></div>'
    return (
        f'<div class="ex card" id="ex{i}" data-i="{i}"><div class="q">{i + 1}. {q}</div>{p}{field}'
        f'<div style="margin-top:8px"><button class="check">بررسی</button></div><div class="fb"></div>{speak_row}</div>'
    )


def body(plan: dict[str, Any], audio: dict[str, str] | None = None) -> str:
    """The lesson's markup and data (no scripts): rendered by `render` or injected by the in-chat app."""
    audio = audio or {}
    title = f"جلسه‌ی {plan['class_session']}: {plan['title']}" if plan.get("class_session") else plan["title"]
    obj = "".join(f"<li>{_inline(o)}</li>" for o in plan.get("objectives_fa", []))

    vocab_rows = []
    for v in plan.get("vocabulary", []):
        fr = speakable(v["french"])
        meta = " · ".join(x for x in [v.get("ipa", ""), v.get("gender", "") and {"m": "مذکر", "f": "مؤنث", "m/f": "مذکر/مؤنث"}.get(v["gender"], "")] if x)
        note = f'<div class="note">{html.escape(v["notes"])}</div>' if v.get("notes") else ""
        vocab_rows.append(
            f'<div class="row">{_btns(fr)}<div><span class="w" lang="fr">{html.escape(v["french"])}</span> '
            f'<span class="ipa">{html.escape(meta)}</span><div class="fa">{html.escape(v["persian"])}</div>{note}<div class="heard"></div></div></div>'
        )
    ex_rows = [
        f'<div class="row">{_btns(speakable(e["fr"]))}<div><div class="w" lang="fr">{html.escape(e["fr"])}</div>'
        f'<div class="fa">{html.escape(e["fa"])}</div><div class="heard"></div></div></div>'
        for e in plan.get("examples", [])
    ]
    practice = [
        f'<div class="row">{_btns(speakable(s))}<div><div class="w" lang="fr">{html.escape(s)}</div><div class="heard"></div></div></div>'
        for s in plan.get("speaking_practice", [])
    ]
    convo = [
        f'<div class="row">{_btns(speakable(s), listen=False)}<div><div class="w" lang="fr">{html.escape(s)}</div></div></div>'
        for s in plan.get("conversation_fr", [])
    ]
    pit = "".join(f"<li>{_inline(x)}</li>" for x in plan.get("pitfalls_fa", []))
    exercises = [
        {k: e.get(k) for k in ("type", "answers", "options", "open_ended", "explanation_fa")} | {"answers": e.get("answers") or []}
        for e in plan.get("exercises", [])
    ]
    refs = "".join(
        '<li><a href="%s" dir="ltr">%s</a></li>' % (html.escape(r), html.escape(_short_url(r)))
        for r in plan.get("references", [])
        if r.startswith("https://")
    )

    def sec(head: str, body: str, note: str = "") -> str:
        return f'<section><h2>{head}</h2>{note}<div class="card">{body}</div></section>' if body else ""

    practice_s = sec("تمرین تلفظ", "".join(practice))
    pit_s = sec("دام‌ها", f"<ul>{pit}</ul>" if pit else "")
    culture_s = sec("فرهنگ", f"<p>{_inline(plan['culture_fa'])}</p>" if plan.get("culture_fa") else "")
    convo_s = sec("گفتگو با معلم", "".join(convo), '<p class="note">به این سؤال‌ها به فرانسه جواب دهید (در گفتگو با معلم).</p>')
    refs_s = f"<section><h2>منابع</h2><ul>{refs}</ul></section>" if refs else ""
    ex_s = "".join(_exercise(i, e) for i, e in enumerate(plan.get("exercises", [])))
    vocab_s, examples_s = "".join(vocab_rows), "".join(ex_rows)
    lesson_s = markdown(plan.get("explanation_fa", ""))
    head_small = " · ".join(x for x in [plan.get("level", ""), plan.get("stage", ""), f"درس {plan.get('unit', '')}"] if x)
    session_label = title.split(":")[0]
    used = {p: audio[p] for p in phrases(plan) if p in audio}

    def j(x: Any) -> str:
        return json.dumps(x, ensure_ascii=False).replace("<", "\\u003c")

    return f"""<div id="lesson" data-plan="{html.escape(plan['id'])}" data-title="{html.escape(title)}">
<header><div class="in"><small>{html.escape(head_small)}</small>
<h1 lang="fr" id="ptitle">{html.escape(plan['title'])}</h1><div>{html.escape(session_label)}</div><ul>{obj}</ul></div></header>
<div class="flag"></div>
<main>
<section><h2>واژه‌ها: گوش کنید و تکرار کنید</h2>
<p class="note">▶ گوش کنید، 🐢 آهسته، 🎤 خودتان بگویید تا ببینید کدام کلمه درست شنیده شد.</p>
<div class="card">{vocab_s}</div></section>
<section><h2>درس</h2><div class="card">{lesson_s}</div></section>
<section><h2>مثال‌ها</h2><div class="card">{examples_s}</div></section>
{practice_s}{pit_s}{culture_s}
<section><h2>تمرین‌ها</h2>{ex_s}</section>
{convo_s}{refs_s}
</main>
<div class="bar"><span>امتیاز: <span class="score" id="score">0</span></span>
<span><button id="copy">کپی جواب‌ها برای معلم</button> <button id="reset">از نو</button></span><span class="note" id="copied"></span></div>
<script type="application/json" id="audio">{j(used)}</script>
<script type="application/json" id="exercises">{j(exercises)}</script>
</div>"""


def _head(title: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="claude:search" content="An interactive French lesson for Persian speakers. The learner reads the explanation in Persian, plays each French word at normal or slow speed, says it into the microphone to check pronunciation, and answers exercises that are checked on the page.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;700&family=Literata:opsz,wght@7..72,400;7..72,600&display=swap" rel="stylesheet">
<style>{CSS}</style></head>"""


def render(plan: dict[str, Any], audio: dict[str, str] | None = None) -> str:
    """The whole lesson as one standalone page (a browser tab or a Claude artifact)."""
    b = body(plan, audio)
    title = re.search(r'data-title="([^"]*)"', b).group(1)  # type: ignore[union-attr]
    return f"""{_head(html.unescape(title))}
<body>{b}
<script>{JS}
ftfaInit();</script>
</body></html>"""


# ------------------------------------------------------------------ in-chat app (MCP Apps)

APP_URI = "ui://french-teacher-fa/lesson.html"
APP_MIME = "text/html;profile=mcp-app"

BRIDGE = r"""
{
const root = document.getElementById('root');
let rid = 0; const pend = {};
const post = m => window.parent.postMessage(m, '*');
const rpc = (method, params) => new Promise((res, rej) => { const id = ++rid; pend[id] = {res, rej}; post({jsonrpc: '2.0', id, method, params}); });
const note = (method, params) => post({jsonrpc: '2.0', method, params});
const tool = async (name, args) => { const r = await rpc('tools/call', {name, arguments: args});
  if (r.isError) throw new Error('tool'); return r.structuredContent || {}; };
const cache = {};
let cur = null;
async function play(text, slow){
  const k = text + '|' + (slow ? 1 : 0);
  try{
    if (!cache[k]) cache[k] = (await tool('lesson_audio', {text, slow: !!slow})).data_uri;
    if (cur) cur.pause(); cur = new Audio(cache[k]); await cur.play();
  }catch(e){
    try{ const u = new SpeechSynthesisUtterance(text); u.lang = 'fr-FR'; u.rate = slow ? 0.65 : 0.95; speechSynthesis.speak(u); }catch(_){}
  }
}
const b64 = blob => new Promise(r => { const f = new FileReader(); f.onload = () => r(String(f.result).split(',')[1]); f.readAsDataURL(blob); });
async function listen(expected){
  const stream = await navigator.mediaDevices.getUserMedia({audio: true});
  const mr = new MediaRecorder(stream); const chunks = [];
  mr.ondataavailable = e => chunks.push(e.data);
  const stopped = new Promise(r => { mr.onstop = r; });
  mr.start(); await new Promise(r => setTimeout(r, 2500 + 450 * expected.split(/\s+/).length)); mr.stop(); await stopped;
  stream.getTracks().forEach(t => t.stop());
  const blob = new Blob(chunks, {type: mr.mimeType || 'audio/webm'});
  return tool('check_pronunciation', {audio_base64: await b64(blob), mime_type: blob.type, expected_text: expected});
}
let loaded = null;
async function load(planId){
  if (!planId || loaded === planId) return; loaded = planId;
  try{
    const r = await tool('lesson_page_content', {plan_id: planId});
    root.innerHTML = r.html;
    const c = document.getElementById('copy'); if (c) c.textContent = 'فرستادن جواب‌ها برای معلم';
    ftfaInit({play, listen, send: text => rpc('ui/message', {role: 'user', content: {type: 'text', text}})});
  }catch(e){ loaded = null; root.textContent = 'درس باز نشد. از معلم بخواهید دوباره امتحان کند.'; }
}
function theme(ctx){ if (ctx && ctx.theme) document.documentElement.dataset.theme = ctx.theme; }
window.addEventListener('message', e => {
  if (e.source !== window.parent) return;
  const m = e.data; if (!m || m.jsonrpc !== '2.0') return;
  if (m.id != null && !m.method && pend[m.id]){ const p = pend[m.id]; delete pend[m.id]; m.error ? p.rej(m.error) : p.res(m.result); return; }
  if (m.method === 'ui/notifications/tool-input') load(m.params && m.params.arguments && m.params.arguments.plan_id);
  if (m.method === 'ui/notifications/tool-result') load(m.params && m.params.structuredContent && m.params.structuredContent.plan_id);
  if (m.method === 'ui/notifications/host-context-changed') theme(m.params);
  if (m.method && m.id != null && (m.method === 'ui/resource-teardown' || m.method === 'ping')) post({jsonrpc: '2.0', id: m.id, result: {}});
});
const ro = new ResizeObserver(() => note('ui/notifications/size-changed', {width: document.documentElement.scrollWidth, height: document.documentElement.scrollHeight}));
ro.observe(document.documentElement);
rpc('ui/initialize', {appInfo: {name: 'french-teacher-fa', version: '__VERSION__'}, appCapabilities: {availableDisplayModes: ['inline', 'fullscreen']}, protocolVersion: '2026-01-26'})
  .then(r => { theme(r && r.hostContext); note('ui/notifications/initialized', {}); })
  .catch(() => { root.textContent = 'این برنامه نمی‌تواند صفحه‌ی درس را نشان دهد.'; });
}
"""


def app_html(version: str = "") -> str:
    """The in-chat lesson view: loads a plan's page from the server and plays / listens through it."""
    return f"""{_head("درس فرانسه")}
<body><div id="root"><p style="padding:16px">در حال آماده کردن درس…</p></div>
<script>{JS}</script>
<script>{BRIDGE.replace("__VERSION__", version)}</script>
</body></html>"""
