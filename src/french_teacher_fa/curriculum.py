"""Course maps: a book-independent CEFR roadmap, and textbook unit maps.

``ROADMAP`` is the teacher's own A1 → B1 progression (stages A1.1 … B1.2),
aligned with the CEFR (Council of Europe) and common FLE syllabi. Lessons are
tagged with a stage, whatever book or class the material comes from.

``CAFE_CREME_1`` follows the table of contents of *Café Crème 1* (Hachette FLE),
a common textbook in Iranian language institutes. It lists only unit titles and
topics, never textbook content. Learners using another book can point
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


ROADMAP: list[dict[str, Any]] = [
    {
        "stage": "A1.1",
        "title": "Premiers pas — اولین قدم‌ها",
        "can_do": [
            "greet, introduce yourself and others, say goodbye",
            "spell your name, give your nationality, job, phone number",
            "ask and answer simple personal questions",
        ],
        "grammar": [
            "être, avoir, s'appeler; present of -er verbs",
            "noun gender and plural; articles le/la/les, un/une/des",
            "negation ne … pas",
            "questions: intonation, est-ce que, qu'est-ce que",
            "tu / vous; subject pronouns",
        ],
        "vocabulary": ["greetings", "alphabet", "numbers 0–69", "countries and nationalities", "jobs", "classroom"],
        "pronunciation": ["French vowels u / ou, é / è", "silent final letters", "liaison (vous‿êtes) and élision (je m'appelle)"],
        "textbook_units": {"Café Crème 1": ["0", "1", "2"]},
    },
    {
        "stage": "A1.2",
        "title": "La vie de tous les jours — زندگی روزمره",
        "can_do": [
            "talk about family, age, likes and dislikes",
            "tell the time, make an appointment, give an address",
            "order food, buy things, ask prices",
        ],
        "grammar": [
            "possessive adjectives",
            "aller, venir, faire, prendre, vouloir, pouvoir, boire",
            "partitive du / de la / des and pas de",
            "à + article (au, aux), de + article (du, des)",
            "question words où, quand, combien, quel",
            "futur proche (aller + infinitif); imperative",
            "il y a; demonstratives ce / cet / cette / ces",
        ],
        "vocabulary": ["family", "days, months, seasons, weather", "time and daily routine", "food and meals", "shops, colours, clothes", "numbers 70–1000"],
        "pronunciation": ["nasal vowels an / on / in", "the French R", "intonation of questions"],
        "textbook_units": {"Café Crème 1": ["3", "4", "5", "7"]},
    },
    {
        "stage": "A2.1",
        "title": "Raconter — تعریف کردن",
        "can_do": [
            "tell what you did (weekend, holidays, a trip)",
            "talk about health and give advice",
            "ask for and give directions, take transport",
        ],
        "grammar": [
            "passé composé with avoir and être; past participle agreement",
            "pronominal verbs (se lever, s'appeler)",
            "direct object pronouns le / la / les",
            "il faut + infinitive; devoir",
            "time markers: il y a, depuis, pendant, hier, la semaine dernière",
            "comparatives plus / moins / aussi … que",
        ],
        "vocabulary": ["body and health", "sports and leisure", "travel and transport", "city and directions"],
        "pronunciation": ["je / j'ai / j'étais distinctions", "e muet"],
        "textbook_units": {"Café Crème 1": ["6", "8", "9", "10"]},
    },
    {
        "stage": "A2.2",
        "title": "Décrire et se souvenir — توصیف و خاطره",
        "can_do": [
            "describe people, places and your childhood",
            "write a short message or email",
            "make plans and predictions",
        ],
        "grammar": [
            "imparfait; imparfait vs passé composé",
            "indirect object pronouns lui / leur; y and en",
            "futur simple",
            "relative pronouns qui, que, où",
            "superlative; bon / meilleur, bien / mieux",
            "venir de + inf.; être en train de",
        ],
        "vocabulary": ["housing", "work and studies", "feelings", "media and technology"],
        "pronunciation": ["[ə] / [e] / [ɛ] in tenses (je parle / j'ai parlé / je parlais)"],
        "textbook_units": {"Café Crème 1": ["11", "12", "13", "14", "15", "16"]},
    },
    {
        "stage": "B1.1",
        "title": "Donner son avis — نظر دادن",
        "can_do": [
            "give and justify an opinion",
            "talk about hypotheses and wishes",
            "report what someone said",
        ],
        "grammar": [
            "conditionnel présent (politeness, wishes, si + imparfait)",
            "subjonctif présent after il faut que, vouloir que, emotions",
            "relative pronoun dont; ce qui / ce que",
            "plus-que-parfait",
            "reported speech (discours indirect) in the present",
            "cause and consequence: parce que, comme, donc, alors, c'est pourquoi",
        ],
        "vocabulary": ["news and society", "environment", "education", "opinion expressions"],
        "pronunciation": ["rhythm and linking in longer sentences"],
        "textbook_units": {},
    },
    {
        "stage": "B1.2",
        "title": "Argumenter — استدلال کردن",
        "can_do": [
            "argue for and against in a discussion",
            "write a structured text or formal letter",
            "understand the main points of radio, TV and articles",
        ],
        "grammar": [
            "gérondif (en + -ant)",
            "passive voice",
            "double object pronouns (je le lui donne)",
            "concession: bien que, même si, pourtant, malgré",
            "possessive and demonstrative pronouns (le mien, celui-ci)",
            "logical connectors for argument",
        ],
        "vocabulary": ["Francophonie and culture", "work world", "health and science", "formal register"],
        "pronunciation": ["expressive intonation"],
        "textbook_units": {},
    },
]


def find_stages(query: str) -> list[dict[str, Any]]:
    q = query.strip().lower()
    out = []
    for st in ROADMAP:
        if q == st["stage"].lower():
            return [st]
        hay = " ".join([st["title"], *st["can_do"], *st["grammar"], *st["vocabulary"], *st["pronunciation"]]).lower()
        if q in hay:
            out.append(st)
    return out


def stage_for_unit(book: str, unit: str) -> str | None:
    for st in ROADMAP:
        if str(unit) in st["textbook_units"].get(book, []):
            return st["stage"]
    return None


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
