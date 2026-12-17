# Changelog

## 0.10.0
- Every session now follows the real class order. Each lesson plan has a `class_flow`: the
  session's texts and dialogues (scene in Persian plus a few key lines), the words, the teacher's
  notes and the exact book and workbook exercises, step by step, in the order a real online A1
  class taught them, summarised in our own words. It is the first part of
  `skills/french-teacher-fa/sessions/NN.md`, and `begin_lesson_plan` / `next_lesson` tell the
  teacher to follow it; the older material stays as supporting explanation and exercises.
- New "class routine" in the skill: each text is set as a scene, said, said slowly and repeated
  line by line, then its words, then the notes, then the book exercises (made up of the same type
  if the learner has no book).
- `A1_TERM_SESSIONS` (book pages and topics per session) and the skill's syllabus index match the
  real class; sessions 7 and 13 have new titles. A test checks that every plan has a class flow
  that names its book exercises.

## 0.9.2
- The skill now carries the full plan of every session (`skills/french-teacher-fa/sessions/01.md` …
  `24.md`: Persian explanation, examples, every pitfall, culture note, the whole vocabulary with IPA,
  conversation questions, pronunciation lines and all exercises with answers), and the teacher must
  read it and teach all of it. Before, the skill had only a one-paragraph index per session, so
  classes felt thin. Generated from the lesson library by `scripts/build_skill.py`; a test keeps
  the files and the zip in sync.
- Session 4 (tu / vous, moi aussi / moi non plus) is longer: how much you like something
  (beaucoup, un peu, pas du tout), 8 more words (cuisiner, la lecture, On peut se tutoyer ?…),
  4 more exercises including a role-play.

## 0.9.1
- The skill (`skills/french-teacher-fa`) is now a complete teacher on its own: the live, turn-by-turn
  method, voice-mode guidance and a compact plan of all 24 A1 sessions, so it works in any Claude
  chat, including the phone app, without the connector. Ready to upload as
  `skills/french-teacher-fa-skill.zip`, with steps in both READMEs; a test keeps the zip in sync.

## 0.9.0
- Online connector for the Claude phone app and claude.ai: `french-teacher-fa --remote` serves the
  teacher over Streamable HTTP behind an OAuth sign-in (Dynamic Client Registration, PKCE, a
  password page in Persian, rotating refresh tokens stored only as hashes, redirects limited to
  Claude, lock-out after repeated wrong passwords).
- Free hosting recipe for Hugging Face Spaces (`deploy/huggingface-space/`, `docs/remote.md`), with
  the learner's database copied every minute to a private Hugging Face dataset and restored when
  the Space restarts (`pip install "french-teacher-fa[remote]"`).
- In online mode the tools that need the learner's own computer (`speak`, `listen`, Telegram
  export) are left out, and the teacher is told to use the app's voice mode or ask the learner to
  say things aloud.

## 0.8.0
- The teacher is an active, live teacher rather than a book: one small step per message (2–6 lines,
  1–3 sentences in voice mode), every turn ends with something the learner does right away (say
  it, answer, translate one sentence, choose), then a specific reaction and one correction at a
  time, with questions about the learner's life and short role-plays. Lesson plans are the
  teacher's script, revealed through the dialogue; exercises are asked one at a time.
- `show_lesson` becomes an optional review / homework page at the end of a session.

## 0.7.0
- Interactive lesson page (`show_lesson`): each lesson appears inside the chat as an MCP App
  (Claude Desktop, claude.ai), or in the browser with `open_in_browser`. Every French word and
  sentence has play, slow and say-it buttons; say-it records from the microphone and marks the words
  that were understood (offline Whisper on the learner's computer); exercises are answered and
  checked on the page (accent-aware), and the learner sends the answers to the teacher with one click.
  No audio files to download.
- App-only helper tools (`lesson_page_content`, `lesson_audio`, `check_pronunciation`) are hidden
  from the model.

## 0.6.0
- Voice where it helps, as a real class teacher uses it: the class is taught in writing, and voice is
  used for new words, dialogues, pronunciation points and dictations. The teaching method now says so.
- `speak(..., repeat_after_me=True)`: a listen-and-repeat drill in one audio file (each line at
  normal speed, then slowly, then a pause for the learner to say it aloud), followed by a check with
  `listen`.

## 0.5.0
- Self-contained A1 course: the lesson library now has an original plan for every one of the 24
  sessions of a typical A1 term (Café Crème 1 units 0–8 order): families and possessives, dates,
  phone calls and the time, aller/prendre and the imperative, addresses, the restaurant, partitive,
  health, passé composé with avoir and être, the pronoun en, colours and clothes, demonstratives,
  other negations, the train station, leisure and frequency, and an end-of-term review. Each plan
  has a Persian explanation, vocabulary with IPA, exercises with answer keys, a dictation and an
  open writing or speaking task, plus web sources.
- The teacher no longer needs any file from the learner. The Telegram export reader is now
  documented as an optional extra.
- New exercise type `transformation`; a test checks every plan against the tool models.

## 0.4.0
- Bring your own class: `import_class_export` indexes a Telegram Desktop HTML export (class group or
  exercises channel) locally by session, textbook page, exercise and workbook unit;
  `get_class_material` returns the instructions, exercise and answer-key photos (as images) and audio
  paths. Data stays on the learner's computer.
- `listen(language="fa")` transcribes Persian audio explanations too.

## 0.3.0
- A1 term map: what each of the 24 sessions of a typical Café Crème 1 A1 term (units 0–8) covers;
  `find_course_unit("session 5")`, and `next_lesson` shows the sessions of the current unit.
- Lesson library: sessions 1–3 as full researched plans (greetings and être; likes, noun gender and
  accents; alphabet, -er verbs, negation, questions, plural).

## 0.2.0
- The teacher leads the class: `next_lesson` builds today's agenda (review, weak-point drill,
  main lesson, speaking, exercises, wrap-up); `start_class` prompt.
- Lesson library with ready-made researched plans (`list_lesson_plans`, `begin_lesson_plan`,
  `complete_lesson_plan`). First plan: A1.1 « Bienvenue ! Se saluer et se présenter ».
- Voice, both ways: `speak` (French and Persian neural voices) and `listen` (microphone or
  voice-note file, offline transcription, word-by-word pronunciation check).
- Book-independent CEFR roadmap A1.1 → B1.2; Café Crème 1 becomes one textbook mapped onto it.
- Web research is now mandatory every session.
- Dictation exercises with hidden audio text.

## 0.1.0
- First version: lessons from class material, vocabulary with spaced repetition, exercises with
  hidden answer key, accent-aware checking, feedback and mistake log, progress, Wiktionnaire lookup.
