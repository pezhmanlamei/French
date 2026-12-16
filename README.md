# french-teacher-fa — معلم فرانسه

**A French teacher for Persian (Farsi) speakers, as an MCP connector for Claude.**

**The teacher leads the class, and it works out of the box for anyone.** It ships with a complete
A1 course: **24 ready lessons** (Café Crème 1 units 0–8 order) with explanations in Persian,
vocabulary with IPA, exercises with answer keys, dictations and speaking tasks, all original
material written for this project. Open a chat and it greets you, sets today's agenda from your
level, your weak points and its lesson library, and teaches, **in Persian**, by text and by voice.
You need no class, no book and no files. If you do have a class, paste the day's material and that
becomes the lesson instead. Every session it **researches on the web** (rules, usage, authentic examples,
culture, with sources), talks with you in simple French, uses voice where it helps (new words and
dialogues as listen-and-repeat drills, pronunciation points, dictations),
**listens** to you speak and points out pronunciation problems, gives exercises, corrects them, and
keeps your vocabulary in a spaced-repetition deck. Everything is saved locally, so every lesson
builds on your history and your recurring mistakes.

[فارسی ← README.fa.md](README.fa.md)

```
You:     (paste) «Aujourd'hui : les articles partitifs. Je bois du café, je mange de la salade…»
Teacher: سلام! امروز روز چهارم پشت سر هم است که درس می‌خوانید 🔥 ۸ لغت برای مرور دارید.
         مطلب امروز درباره‌ی حرف تعریف بخشی (article partitif) است — درس ۵ کتاب Café Crème 1…
         | Français | تلفظ | فارسی | مثال | …
         «بیشتر بدانیم»: … (with sources)
         حالا شما: **Qu'est-ce que vous mangez le matin ?**
         … تمرین‌ها (۸ سؤال) …
You:     1. du  2. de la  3. du …
Teacher: نمره: ۷۵ از ۱۰۰ — آفرین! سؤال ۳: **pas de café** نه «pas du café»؛ بعد از منفی …
```

## Quickest start: in the Claude app, phone included (no install)

The teacher also comes as a **Claude skill**: the live, turn-by-turn method and the 24 A1 sessions
plus the full plan of every session (explanation, all the words with IPA, examples, pitfalls, culture, exercises with answers). It works in any chat on claude.ai and in the Claude phone app, in text and voice mode.

1. Download [french-teacher-fa-skill.zip](https://github.com/pezhmanlamei/French/raw/main/skills/french-teacher-fa-skill.zip).
2. On claude.ai in a computer browser: **Settings → Capabilities**, turn on code execution
   ("Create and edit files") if it is off.
3. Open **Plugins** in the sidebar (or **Customize → Skills**), **Add / +**, **Upload**, and choose the zip.
   If you already have an older `french-teacher-fa` skill, delete it first.
4. In the Claude app on your phone (same account), start a new chat and write or say:
   «کلاس فرانسه، جلسه ۱».

The skill has no database: at the end of each class the teacher tells you which session to ask for
next time. For saved progress, flashcards and the full lesson plans, add the connector below as well.

## What's inside

| Part | What it does |
| --- | --- |
| **MCP server** (`french-teacher-fa`) | 25 model tools (plus 3 used only by the lesson page): session start and class planning (`next_lesson`), lesson library, interactive lesson page (`show_lesson`, MCP Apps), voice (`speak`, `listen`), learner profile, CEFR roadmap + textbook map, lessons, vocabulary + Leitner flashcards, exercise sets with a hidden answer key (incl. dictations), automatic checking (accent-aware), feedback and mistake log, progress, Wiktionnaire lookup. 5 prompts and 5 resources. |
| **Teaching method** | Built into the server's instructions: lead the class, speak Persian, teach in writing and use voice for pronunciation and listening, research on the web every session and cite sources, target the classic difficulties of Persian speakers (gender, articles, partitive, être/avoir, u/ou, nasal vowels…). |
| **Lesson library** (`src/french_teacher_fa/lessons/`) | A full A1 term: 24 ready-made, researched lesson plans (one per session of a typical 24-session A1 term) that the teacher runs on its own, each with a Persian explanation, examples, pitfalls for Persian speakers, culture, vocabulary with IPA, 9–12 exercises with answer keys, a dictation and a free writing or speaking task, and web sources. Original material, not copied from any textbook. Format: [docs/lesson-plan-format.md](docs/lesson-plan-format.md). |
| **Your class, privately (optional)** | Not needed to use the teacher. `import_class_export` reads a Telegram Desktop export of your class group or exercises channel on your computer and indexes it by session, textbook page, exercise and workbook unit. `get_class_material` then shows the teacher the exact instructions, exercise photos, answer-key photos and audio explanations, so it can assign the real book exercises and check your answers against the class key. Nothing leaves your computer and nothing goes into this repository. |
| **Voice** | Speaks French and Persian with natural neural voices (`edge-tts`, needs internet). Listens through the microphone or a voice-note file and transcribes offline (`faster-whisper`) to check pronunciation word by word. |
| **Skill** (`skills/french-teacher-fa`) | The same teacher as a Claude skill, for apps that support skills. |
| **Claude Code plugin** | `.claude-plugin/` + `.mcp.json`: installs the server and the skill together. |
| **Course maps** | A book-independent CEFR roadmap A1.1 → B1.2, the unit map of *Café Crème 1*, and what each session of a typical 24-session A1 term (units 0–8) covers. Use another book with `FRENCH_TEACHER_CURRICULUM=/path/to/book.json`. |

Your data stays on your computer in `~/.french-teacher-fa/teacher.db` (SQLite). Set
`FRENCH_TEACHER_DATA_DIR` to keep it elsewhere, e.g. a synced folder.

## Install

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) (one command on Windows:
`powershell -c "irm https://astral.sh/uv/install.ps1 | iex"`), or plain Python 3.10+.


### Claude Desktop (Windows / macOS)

Settings → Developer → **Edit Config**, and add:

```json
{
  "mcpServers": {
    "french-teacher-fa": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/pezhmanlamei/French",
               "--with", "faster-whisper", "--with", "sounddevice",
               "french-teacher-fa"]
    }
  }
}
```

Restart Claude Desktop. In a new chat write «کلاس امروز را شروع کن» (or pick the `start_class`
prompt), or paste your class material with «درس امروز».

The two `--with` lines add listening (speech recognition, about 500 MB on first use for the
Whisper model). Leave them out if you only want the teacher to speak. Set
`FRENCH_TEACHER_WHISPER_MODEL=base` in `"env"` for a smaller, faster model.

<details>
<summary>Without uv (pip / conda)</summary>

```bash
pip install "french-teacher-fa[voice] @ git+https://github.com/pezhmanlamei/French"
```

then in the config use the full path of the Python that has it installed, for example:

```json
"french-teacher-fa": {
  "command": "C:\\Users\\you\\miniconda3\\python.exe",
  "args": ["-m", "french_teacher_fa"]
}
```
</details>

### Claude Code

```bash
/plugin marketplace add pezhmanlamei/French
/plugin install french-teacher-fa@french-teacher-fa
```

or only the server: `claude mcp add french-teacher-fa -- uvx --from git+https://github.com/pezhmanlamei/French french-teacher-fa`

### Claude on your phone and on claude.ai (online, with a password)

`french-teacher-fa --remote` runs the teacher online behind an OAuth sign-in with a password you
choose, so you can add it to your Claude account as a custom connector and use it in the **Claude
phone app** (text and voice mode) and on claude.ai. A free, step-by-step setup on Hugging Face
Spaces (no credit card; progress backed up to a private dataset) is in
[docs/remote.md](docs/remote.md); the two files the Space needs are in
[deploy/huggingface-space/](deploy/huggingface-space/).

## Optional: bring your own class

The teacher does not need this: the built-in lessons cover the whole A1 term. It is only for
learners who follow a class on Telegram and want the teacher to use that class's own exercises.
In Telegram Desktop open your class group or channel → ⋮ → **Export chat history** → format
**HTML** (tick photos, voice messages and files). Then tell the teacher:
«کلاس من را از این پوشه وارد کن: C:\Users\you\Downloads\Telegram Desktop\ChatExport_…». It
calls `import_class_export` once; from then on it knows what your class did in each session.

## How a class goes

1. **Start**: the teacher calls `start_session` and greets you with your streak, reviews due and weak points.
2. **Agenda**: with no material from you, `next_lesson` picks today's lesson (next plan in the library for your unit/stage, or one built from the roadmap) plus a warm-up review and a drill on your weakest point. If you paste the day's Telegram posts, those become the lesson.
3. **Research**: every session the teacher searches the web (Le Robert, Larousse, Wiktionnaire, TV5Monde, RFI…) for the rule, usage and an authentic example or cultural note, with sources.
4. **A live lesson, turn by turn**: the teacher teaches one small thing at a time and always hands the turn back to you: say it, answer, translate one sentence, play a short role. You answer by typing or speaking; it reacts, fixes one thing, and moves on. In a voice mode it simply talks with you.
5. **Review page (optional)**: at the end, `show_lesson` opens the lesson as an interactive page inside the chat for review and homework.
6. **Exercises**: 6–10 mixed items (fill-in, conjugation, translation fa→fr, word order, multiple choice, dictation, a short writing task).
7. **Feedback**: answers are checked (accent mistakes are spotted separately), explained in Persian, and every mistake is logged by category.
8. **Review**: due flashcards (Persian → French). Correct answers come back later and later; wrong ones come back tomorrow.

## Tools

| Tool | Purpose |
| --- | --- |
| `start_session` | Profile, streak, reviews due, weak points, last lesson |
| `next_lesson` | Today's agenda: what to teach next and in what order |
| `list_lesson_plans`, `begin_lesson_plan`, `complete_lesson_plan` | Run lessons from the library |
| `import_class_export`, `get_class_material` | Index your class's Telegram export; pull up a session's or page's instructions, exercise and answer photos, audio |
| `show_lesson` | The lesson as an interactive page inside the chat (MCP Apps, Claude Desktop / claude.ai) or in the browser: play, slow and say-it buttons beside every word (pronunciation checked through the microphone), exercises answered and checked in place, answers sent to the teacher with one click |
| `speak` | Say French or Persian aloud (neural voice, optional slow speed); `repeat_after_me` builds a drill: each line normal, slow, then a pause to repeat |
| `listen` | Record the learner (or read a voice note), transcribe, compare with the expected sentence |
| `update_profile` | Name, level, textbook, current unit, goals, notes |
| `find_course_unit` | Where a topic sits: CEFR roadmap stage and textbook unit |
| `save_lesson`, `list_lessons`, `get_lesson` | Lesson archive (original material + analysis + sources) |
| `add_vocabulary`, `search_vocabulary` | Word notebook with Persian meanings, IPA, gender, examples |
| `get_due_reviews`, `record_review` | Leitner spaced repetition (6 boxes: 1, 2, 4, 8, 16, 35 days) |
| `lookup_word` | Wiktionnaire: IPA, gender, definitions, examples |
| `create_exercises`, `get_exercises` | Exercise sets; the answer key stays on the server |
| `check_answers` | Auto-check: correct / accent_error / wrong / needs_teacher_review |
| `record_feedback` | Feedback + categorised mistakes (gender, article, conjugation, auxiliary…) |
| `get_progress` | Streak, words mastered, accuracy, top mistakes |

## Develop

```bash
pip install -e ".[dev]"
pytest
npx @modelcontextprotocol/inspector french-teacher-fa   # try the tools by hand
```

The teacher's personality and method live in `src/french_teacher_fa/teacher.py`; edit it to change
how it teaches. Contributions welcome, especially lesson plans (see
[docs/lesson-plan-format.md](docs/lesson-plan-format.md)) and course maps for other textbooks
(Alter Ego, Édito, Saison, Cosmopolite…).

## License

MIT. *Café Crème* is a trademark of Hachette FLE; this project only lists its unit titles and
topics so lessons can be linked to the course, and contains no textbook content.
