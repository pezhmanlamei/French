# french-teacher-fa — معلم فرانسه

**A French teacher for Persian (Farsi) speakers, as an MCP connector for Claude.**

You paste the day's material from your French class (for example from the class Telegram group or
channel). The teacher explains it **in Persian**, researches it deeper on the web, talks with you
about it in simple French, gives you exercises, corrects them with feedback, and keeps your
vocabulary in a spaced-repetition deck. Everything is saved locally, so every lesson builds on your
history and your recurring mistakes.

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

## What's inside

| Part | What it does |
| --- | --- |
| **MCP server** (`french-teacher-fa`) | 16 tools: session start, learner profile, course map, lessons, vocabulary + Leitner flashcards, exercise sets with a hidden answer key, automatic checking (accent-aware), feedback and mistake log, progress report, Wiktionnaire lookup. 4 prompts (daily lesson, review, conversation, correction) and 3 resources. |
| **Teaching method** | Built into the server's instructions: speak Persian, research deeper and cite sources, target the classic difficulties of Persian speakers (gender, articles, partitive, être/avoir, u/ou, nasal vowels…). |
| **Skill** (`skills/french-teacher-fa`) | The same teacher as a Claude skill, for apps that support skills. |
| **Claude Code plugin** | `.claude-plugin/` + `.mcp.json`: installs the server and the skill together. |
| **Course map** | Unit map of *Café Crème 1* (A1). Use another book with `FRENCH_TEACHER_CURRICULUM=/path/to/book.json`. |

Your data stays on your computer in `~/.french-teacher-fa/teacher.db` (SQLite). Set
`FRENCH_TEACHER_DATA_DIR` to keep it elsewhere, e.g. a synced folder.

## Install

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) (one command on Windows:
`powershell -c "irm https://astral.sh/uv/install.ps1 | iex"`), or plain Python 3.10+.

Replace `OWNER` below with the GitHub account that hosts this repository.

### Claude Desktop (Windows / macOS)

Settings → Developer → **Edit Config**, and add:

```json
{
  "mcpServers": {
    "french-teacher-fa": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/OWNER/french-teacher-fa", "french-teacher-fa"]
    }
  }
}
```

Restart Claude Desktop. In a new chat, click **+ → Add from french-teacher-fa → daily_lesson**, or
just write «درس امروز» and paste your material.

<details>
<summary>Without uv (pip / conda)</summary>

```bash
pip install git+https://github.com/OWNER/french-teacher-fa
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
/plugin marketplace add OWNER/french-teacher-fa
/plugin install french-teacher-fa@french-teacher-fa
```

or only the server: `claude mcp add french-teacher-fa -- uvx --from git+https://github.com/OWNER/french-teacher-fa french-teacher-fa`

### Claude on the web / mobile (custom connector)

Custom connectors on claude.ai need a public **HTTPS** URL. Run the server in HTTP mode
(`french-teacher-fa --http --port 8000`, endpoint `/mcp`) behind a tunnel or host of your choice and
add that URL under Settings → Connectors → Add custom connector. The server has no login of its
own, so anyone with the URL could read your lessons: only do this behind an authenticating proxy
or for short sessions.

## How a day goes

1. **Start**: the teacher calls `start_session` and greets you with your streak, reviews due and weak points.
2. **Material**: paste the day's Telegram posts. The teacher links them to the textbook unit, researches deeper (Le Robert, Larousse, Wiktionnaire, TV5Monde…) and teaches in Persian.
3. **Talk**: two or three questions in French about the topic, corrected kindly.
4. **Exercises**: 6–10 mixed items (fill-in, conjugation, translation fa→fr, word order, multiple choice, a short writing task).
5. **Feedback**: answers are checked (accent mistakes are spotted separately), explained in Persian, and every mistake is logged by category.
6. **Review**: due flashcards (Persian → French). Correct answers come back later and later; wrong ones come back tomorrow.

## Tools

| Tool | Purpose |
| --- | --- |
| `start_session` | Profile, streak, reviews due, weak points, last lesson |
| `update_profile` | Name, level, textbook, current unit, goals, notes |
| `find_course_unit` | Which textbook unit covers a topic or grammar point |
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
how it teaches. Contributions welcome, especially course maps for other textbooks
(Alter Ego, Édito, Saison, Cosmopolite…).

## License

MIT. *Café Crème* is a trademark of Hachette FLE; this project only lists its unit titles and
topics so lessons can be linked to the course, and contains no textbook content.
