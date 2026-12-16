from french_teacher_fa.dictionary import parse_wikitext

SAMPLE = """
== {{langue|fr}} ==
=== {{S|étymologie}} ===
: Du latin ''panis''.

=== {{S|nom|fr}} ===
{{fr-rég|pɛ̃}}
'''pain''' {{pron|pɛ̃|fr}} {{m}}
# [[aliment|Aliment]] fait de [[farine]], d’eau, de sel et de levure, cuit au four.
#* {{exemple|Acheter du '''pain''' à la boulangerie.|lang=fr}}
# {{figuré|fr}} [[nourriture|Nourriture]] en général.

==== {{S|synonymes}} ====
* [[baguette]]

== {{langue|en}} ==
=== {{S|nom|en}} ===
'''pain''' {{pron|peɪn|en}}
# [[douleur|Douleur]].
"""


def test_parse_french_entry_only():
    r = parse_wikitext("pain", SAMPLE)
    assert r["found"] is True
    e = r["entries"][0]
    assert e["part_of_speech"] == "nom"
    assert e["ipa"] == "/pɛ̃/"
    assert e["gender"] == "masculin"
    assert e["definitions_fr"][0].startswith("Aliment fait de farine")
    assert e["definitions_fr"][1] == "(figuré) Nourriture en général."
    assert e["examples_fr"] == ["Acheter du pain à la boulangerie."]
    assert all("Douleur" not in d for d in e["definitions_fr"])


def test_missing_french_section():
    assert parse_wikitext("x", "== {{langue|en}} ==")["found"] is False
