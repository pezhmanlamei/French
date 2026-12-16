from datetime import date

from french_teacher_fa.grading import grade, normalize
from french_teacher_fa.srs import MAX_BOX, next_box, next_due


def test_forgiving_about_case_spaces_apostrophes_and_final_punctuation():
    assert grade("  J’ai  mangé. ", ["j'ai mangé"]) == "correct"
    assert grade("Tu viens ?", ["Tu viens?"]) == "correct"


def test_accent_error_is_its_own_verdict():
    assert grade("ete", ["été"]) == "accent_error"
    assert grade("Je suis alle", ["Je suis allé", "Je suis allée"]) == "accent_error"


def test_wrong_and_multiple_accepted_answers():
    assert grade("Je suis allée", ["Je suis allé", "Je suis allée"]) == "correct"
    assert grade("J'ai allé", ["Je suis allé"]) == "wrong"
    assert grade("x", []) == "wrong"


def test_normalize_handles_french_spacing():
    assert normalize("« Bonjour » !") == normalize("«Bonjour»!")


def test_leitner_boxes():
    assert next_box(1, True) == 2
    assert next_box(4, False) == 1
    assert next_box(MAX_BOX, True) == MAX_BOX
    assert next_due(1, date(2026, 1, 1)) == date(2026, 1, 2)
