from datetime import date, timedelta

from french_teacher_fa.store import Store


def make(today=date(2026, 12, 16)):
    return Store(":memory:", today=today)


def test_vocabulary_dedup_and_reviews():
    s = make()
    r = s.add_vocabulary([{"french": "la gare", "persian": "ایستگاه قطار", "gender": "f"}])
    assert r == {"added": ["la gare"], "updated": []}
    r = s.add_vocabulary([{"french": "La  gare", "persian": "ایستگاه راه‌آهن"}])
    assert r == {"added": [], "updated": ["La  gare"]}
    assert s.find_word("la gare")["persian"] == "ایستگاه راه‌آهن"
    assert s.find_word("la gare")["gender"] == "f"  # not erased by the update
    assert s.count_due() == 1
    w = s.record_review("la gare", True)
    assert w["box"] == 2 and w["due_date"] == "2026-12-18"
    assert s.count_due() == 0
    w = s.record_review("la gare", False)
    assert w["box"] == 1
    assert s.record_review("inconnu", True) is None


def test_exercises_check_and_feedback():
    s = make()
    lid = s.save_lesson(title="Le partitif", source_text="Je bois du café.", summary_fa="حرف تعریف بخشی")
    set_id = s.save_exercise_set(
        "Partitif",
        [
            {"type": "fill_in_blank", "prompt": "Je bois ___ thé.", "answers": ["du"], "instructions_fa": "جای خالی"},
            {"type": "fill_in_blank", "prompt": "Il est ___ (aller).", "answers": ["allé"]},
            {"type": "multiple_choice", "prompt": "Je ne bois pas ___ café.", "options": ["du", "de"], "answers": ["de"]},
            {"type": "free_writing", "prompt": "Décrivez votre petit-déjeuner."},
            {"type": "fill_in_blank", "prompt": "Elle mange ___ pain.", "answers": ["du"]},
        ],
        lesson_id=lid,
    )
    learner_view = s.get_exercise_set(set_id)
    assert "answers" not in learner_view["exercises"][0]
    assert learner_view["exercises"][3]["open_ended"] is True

    res = s.check_answers(set_id, {1: "du", 2: "alle", 3: "du", 4: "Je mange du pain."})
    verdicts = [r["verdict"] for r in res["results"]]
    assert verdicts == ["correct", "accent_error", "wrong", "needs_teacher_review", "unanswered"]
    assert res["auto_score_percent"] == 33.3

    s.record_feedback(
        "خوب بود",
        [{"category": "negation", "wrong": "pas du café", "correct": "pas de café"},
         {"category": "accent", "wrong": "alle", "correct": "allé"}],
        set_id=set_id,
        score=60,
    )
    p = s.progress()
    assert p["lessons_total"] == 1
    assert p["exercise_answers_in_period"] == 4
    assert {m["category"] for m in p["top_mistakes"]} == {"negation", "accent"}
    assert s.get_lesson(lid)["exercise_sets"][0]["id"] == set_id


def test_streak_counts_consecutive_days():
    s = make()
    for d in ("2026-12-13", "2026-12-14", "2026-12-15"):
        s.conn.execute("INSERT INTO activity(day) VALUES (?)", (d,))
    assert s.streak() == 3  # today not done yet, streak still alive
    s.add_vocabulary([{"french": "bonjour", "persian": "سلام"}])
    assert s.streak() == 4
    s._fixed_today = date(2026, 12, 16) + timedelta(days=2)
    assert s.streak() == 0


def test_profile_roundtrip():
    s = make()
    s.update_profile(name="Pezhman", level="A1", current_unit="5")
    s.update_profile(current_unit="6", goals=None)
    assert s.get_profile() == {"name": "Pezhman", "level": "A1", "current_unit": "6"}
