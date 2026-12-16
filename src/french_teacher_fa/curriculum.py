"""Course map used to link daily class material to a textbook unit.

The built-in map follows the table of contents of *Café Crème 1* (Hachette FLE),
a common A1 textbook in Iranian language institutes. It lists only unit titles
and topics, never textbook content. Learners using another book can point
``FRENCH_TEACHER_CURRICULUM`` at a JSON file with the same shape.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

CAFE_CREME_1: dict[str, Any] = {
    "book": "Café Crème 1",
    "level": "A1",
    "units": [
        {
            "unit": "0",
            "title": "Bienvenue !",
            "part": "Partie 1 : Bonjour…",
            "theme": "la présentation",
            "skills": ["se saluer, se présenter"],
            "vocabulary": ["les mots dans la classe"],
            "grammar": ["je m'appelle…"],
        },
        {
            "unit": "1",
            "title": "Préférences",
            "part": "Partie 1 : Bonjour…",
            "theme": "les goûts",
            "skills": [
                "exprimer une appréciation",
                "dire ce que l'on aime, ce que l'on n'aime pas",
                "demander à quelqu'un ce qu'il aime",
                "tu ou vous",
            ],
            "vocabulary": ["les goûts : sport, spectacle, transport", "aimer, préférer + nom et + infinitif"],
            "grammar": [
                "phrase affirmative et négative",
                "l'interrogation",
                "moi, toi, vous",
                "verbes en -er : je, tu, vous",
                "articles définis",
                "le pluriel des noms",
            ],
        },
        {
            "unit": "2",
            "title": "Portraits",
            "part": "Partie 1 : Bonjour…",
            "theme": "l'identité",
            "skills": [
                "dire son nom, sa nationalité, sa profession",
                "demander à quelqu'un son identité",
                "remplir une fiche",
            ],
            "vocabulary": ["noms de métiers et lieux de travail", "adjectifs de nationalité", "chiffres et nombres"],
            "grammar": [
                "l'interrogation",
                "verbe être + adjectif de nationalité",
                "être + nom de profession",
                "conjugaisons : être, verbes en -er",
                "articles indéfinis",
            ],
        },
        {
            "unit": "3",
            "title": "Moi et les autres",
            "part": "Partie 1 : Bonjour…",
            "theme": "les rencontres informelles, les salutations",
            "skills": [
                "saluer une personne, présenter des personnes",
                "dire et demander l'âge",
                "parler du temps qu'il fait",
            ],
            "vocabulary": ["les salutations", "les jours de la semaine, les saisons, les mois", "les nombres", "la famille"],
            "grammar": [
                "le verbe avoir : conjugaison et emplois",
                "les adjectifs possessifs",
                "la préposition de + article",
                "l'interrogation avec qui, qui est-ce",
                "c'est…",
            ],
        },
        {
            "unit": "4",
            "title": "Carnet d'adresses",
            "part": "Partie 1 : Bonjour…",
            "theme": "les moments et lieux des rendez-vous",
            "skills": [
                "téléphoner pour prendre rendez-vous",
                "fixer l'heure et le lieu",
                "demander, donner une adresse",
            ],
            "vocabulary": ["les mots pour dire l'heure", "les moments de la journée"],
            "grammar": [
                "les adjectifs possessifs",
                "l'interrogation : où, quand",
                "préposition à + article défini",
                "impératif des verbes en -er",
                "verbes aller et prendre",
            ],
        },
        {
            "unit": "5",
            "title": "La pause de midi",
            "part": "Partie 2 : À mon avis…",
            "theme": "les aliments, le restaurant",
            "skills": ["au restaurant", "inviter quelqu'un à la maison", "faire des propositions"],
            "vocabulary": ["la quantité", "les repas"],
            "grammar": [
                "les articles partitifs : du, de l', de la, des",
                "pas de",
                "les verbes boire, venir et manger",
                "l'interrogation avec quel",
                "moi, toi, lui, elle",
                "il y a",
                "on = nous",
            ],
        },
        {
            "unit": "6",
            "title": "Sport et santé",
            "part": "Partie 2 : À mon avis…",
            "theme": "la forme et la santé",
            "skills": ["dire qu'on est malade, s'adresser à un médecin", "ordonner, conseiller"],
            "vocabulary": ["le corps humain", "les sports", "la quantité"],
            "grammar": [
                "les verbes faire et dire",
                "passé composé avec avoir",
                "l'interrogation : combien de",
                "le pronom en",
                "il faut + infinitif",
            ],
        },
        {
            "unit": "7",
            "title": "De toutes les couleurs",
            "part": "Partie 2 : À mon avis…",
            "theme": "la mode",
            "skills": ["conseiller", "donner son opinion", "acheter", "se repérer dans un espace intérieur"],
            "vocabulary": ["les couleurs", "les vêtements", "l'orientation dans l'espace"],
            "grammar": [
                "les démonstratifs : ce, cet, cette, ces",
                "les quantificateurs : beaucoup, très, trop, assez",
                "je pense que",
                "les verbes acheter, payer, finir et choisir",
                "les nombres ordinaux",
            ],
        },
        {
            "unit": "8",
            "title": "Un aller-retour",
            "part": "Partie 2 : À mon avis…",
            "theme": "les voyages, les vacances",
            "skills": [
                "comprendre les annonces à la gare",
                "prendre le train",
                "parler des vacances",
                "exprimer ses goûts",
            ],
            "vocabulary": [
                "les activités de vacances",
                "l'expression du temps : souvent, rarement, tous les jours, la semaine / l'année dernière, "
                "en retard, en avance, à l'heure…",
            ],
            "grammar": [
                "le passé composé avec être",
                "les verbes partir et descendre, vouloir, pouvoir, devoir",
                "emploi de alors",
                "les adjectifs qualificatifs",
            ],
        },
        {
            "unit": "9",
            "title": "Au travail !",
            "part": "Partie 3 : Dis pourquoi…",
            "theme": "la vie professionnelle",
            "skills": [
                "comprendre la cause d'un événement dans un texte écrit",
                "demander et donner des informations à partir d'une annonce professionnelle",
            ],
            "vocabulary": ["l'expérience professionnelle", "le parcours professionnel"],
            "grammar": [
                "l'interrogation avec pourquoi",
                "à cause de, parce que",
                "le comparatif",
                "les prépositions de temps",
                "les prépositions devant un nom de pays",
            ],
        },
        {
            "unit": "10",
            "title": "En famille",
            "part": "Partie 3 : Dis pourquoi…",
            "theme": "les relations familiales",
            "skills": [
                "comprendre un texte informatif écrit",
                "donner / comprendre des explications dans un échange oral",
                "donner son emploi du temps quotidien",
            ],
            "vocabulary": ["jouer à / faire de", "les contraires : adjectifs et verbes"],
            "grammar": [
                "les pronoms personnels COD : le, la, l', les",
                "la comparaison",
                "verbes + infinitif avec à, de ou sans préposition",
            ],
        },
        {
            "unit": "11",
            "title": "Autour d'un verre",
            "part": "Partie 3 : Dis pourquoi…",
            "theme": "le café comme lieu de rencontre, la conversation au bistrot",
            "skills": [
                "comprendre et analyser un fait de société dans un texte écrit",
                "comprendre / exprimer le but",
                "exprimer l'appréciation",
                "demander / donner / refuser des conseils",
            ],
            "vocabulary": ["quelqu'un / quelque chose", "ne … personne / ne … rien", "mots pour exprimer son opinion"],
            "grammar": [
                "les pronoms personnels COI : lui, leur",
                "les verbes plaire, écrire, vivre et envoyer",
                "le futur proche : aller + infinitif",
                "le superlatif de l'adjectif",
            ],
        },
        {
            "unit": "12",
            "title": "Embouteillages",
            "part": "Partie 3 : Dis pourquoi…",
            "theme": "les moyens de transport, la circulation",
            "skills": [
                "comprendre et rédiger un texte informatif",
                "s'excuser dans une situation formelle et se justifier",
            ],
            "vocabulary": ["les bâtiments d'une ville", "l'expression de la chronologie", "l'expression pour s'excuser"],
            "grammar": ["le futur simple", "la négation", "l'interrogation : préposition + qui", "le verbe savoir"],
        },
        {
            "unit": "13",
            "title": "Souvenirs d'enfance",
            "part": "Partie 4 : Alors, raconte…",
            "theme": "des histoires vécues",
            "skills": ["parler de soi : raconter des événements au passé et les situer dans le passé"],
            "vocabulary": ["les mots pour exprimer les sentiments"],
            "grammar": [
                "l'imparfait",
                "l'opposition imparfait / passé composé",
                "il y a",
                "la subordonnée temporelle avec quand",
                "le verbe connaître",
            ],
        },
        {
            "unit": "14",
            "title": "Histoires vraies",
            "part": "Partie 4 : Alors, raconte…",
            "theme": "la vie privée",
            "skills": ["raconter des événements"],
            "vocabulary": ["les loisirs", "la description d'un logement"],
            "grammar": [
                "les verbes pronominaux",
                "le passé récent : venir de + infinitif",
                "être en train de",
                "depuis",
                "le pronom relatif qui",
            ],
        },
        {
            "unit": "15",
            "title": "Une journée à Paris",
            "part": "Partie 4 : Alors, raconte…",
            "theme": "la journée d'un touriste",
            "skills": [
                "demander / donner / comprendre des informations sur des itinéraires",
                "parler de l'endroit où l'on habite",
            ],
            "vocabulary": ["les monuments", "s'orienter dans l'espace", "donner des mesures"],
            "grammar": ["les pronoms y et en", "bien / mieux", "bon / meilleur", "oui et si"],
        },
        {
            "unit": "16",
            "title": "Dénouement",
            "part": "Partie 4 : Alors, raconte…",
            "theme": "une histoire policière",
            "skills": ["raconter une histoire au passé"],
            "vocabulary": [
                "caractériser un personnage, décrire un lieu",
                "construire une histoire chronologiquement",
            ],
            "grammar": [
                "les verbes apercevoir, croire",
                "révisions des temps du passé, de l'emploi des pronoms personnels",
                "le pluriel des noms",
            ],
        },
    ],
}


def load_curriculum() -> dict[str, Any]:
    path = os.environ.get("FRENCH_TEACHER_CURRICULUM")
    if path:
        return json.loads(Path(path).expanduser().read_text(encoding="utf-8"))
    return CAFE_CREME_1


def find_units(curriculum: dict[str, Any], query: str) -> list[dict[str, Any]]:
    """Units whose number, title or any topic contains the query (case-insensitive)."""
    q = query.strip().lower()
    out = []
    for u in curriculum["units"]:
        if q == str(u["unit"]).lower():
            return [u]
        haystack = " ".join(
            [u["title"], u.get("theme", ""), *u.get("skills", []), *u.get("vocabulary", []), *u.get("grammar", [])]
        ).lower()
        if q in haystack:
            out.append(u)
    return out
