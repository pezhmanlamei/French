# Lesson plan format

Each lesson plan is one JSON file in `src/french_teacher_fa/lessons/`, named
`<stage>_u<unit>_<order>_<slug>.json` (e.g. `a1-1_u00_01_bienvenue.json`). The teacher
finds plans with `next_lesson` / `list_lesson_plans` and runs them with `begin_lesson_plan`.
Your own plans can live in any folder named by `FRENCH_TEACHER_LIBRARY`; a plan there with the
same `id` replaces the built-in one.

| Field | Required | Content |
| --- | --- | --- |
| `id` | yes | Unique, same as the file name without `.json` |
| `stage` | yes* | CEFR roadmap stage: `A1.1` … `B1.2` |
| `unit` | yes | Textbook unit it fits (`"0"`–`"16"` for Café Crème 1), or the stage again if none |
| `order` | yes | Order inside the unit (1, 2, …) |
| `class_session` | no | Session of the 24-session A1 term it corresponds to (see `A1_TERM_SESSIONS` in `curriculum.py`) |
| `title` | yes | French title |
| `level` | no | `A1`, `A2`, `B1` |
| `objectives_fa` | yes | What the learner will be able to do, in Persian |
| `grammar_points` | no | Grammar covered (French terms) |
| `explanation_fa` | yes | The lesson itself, Markdown, in Persian with French in **bold** |
| `examples` | no | `[{"fr": …, "fa": …}]` |
| `pitfalls_fa` | no | Typical mistakes of Persian speakers on this point |
| `culture_fa` | no | Cultural note in Persian |
| `conversation_fr` | no | Questions the teacher asks the learner in French |
| `speaking_practice` | no | Sentences the learner says aloud (checked with `listen`) |
| `vocabulary` | yes | Same fields as the `add_vocabulary` tool (`french`, `persian`, `ipa`, `gender`, `example_fr`, …) |
| `exercises` | yes | Same fields as `create_exercises` (`type`, `skill`, `instructions_fa`, `prompt`, `options`, `answers`, `explanation_fa`, `open_ended`, `audio_text` for dictations) |
| `references` | yes* | URLs of the web sources used |

\* Checked by the tests.

## Rules for new plans

- Written in the teacher's own words. Never copy textbook pages or class handouts, and never
  include anyone's personal data (names of real classmates, scores, messages).
- Researched: at least two reliable web sources in `references`, and something beyond the
  textbook (authentic example, cultural note, usage nuance).
- IPA for every word; an approximate Persian-script reading in `notes` for beginners.
- Exercises: 6–10 items, mixed skills, at least one listening item (`audio_text`) and one
  productive task (`free_writing` or `speaking`). Give every acceptable answer in `answers`.
