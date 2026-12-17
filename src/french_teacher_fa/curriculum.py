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


# A typical 24-session A1 term built on Café Crème 1, units 0–8 (one session ≈ 90 minutes of
# study). Summarised in our own words from a real online class's session plan; page numbers refer
# to the student book. The teacher uses it to know what a class covers at a given session.
A1_TERM_SESSIONS: list[dict[str, Any]] = [
    {"session": 1, "unit": "0", "pages": "6–8", "topics": ["Bonjour: greeting, madame / mademoiselle / monsieur, professeur de français, étudiant(e)", "Comment allez-vous ? formal and informal greetings", "grammar: je m'appelle / je suis", "classroom phrases (Boîte à outils)", "s'appeler and tu / vous", "Présentations: dialogues A and B (nationality, job, j'habite à)", "être: je suis, tu es, vous êtes"]},
    {"session": 2, "unit": "1", "pages": "10–13", "topics": ["song J'aime… / Je n'aime pas…", "nationalities masculine / feminine", "formal and informal ça va", "j'habite à + city", "J'aime le cinéma et le théâtre (no repeated verb)", "noun gender: le, la, l', les; check the dictionary (nm / nf)", "accents are compulsory", "Génial ! C'est beau / magnifique / bizarre / horrible", "Workbook unit 1, ex. 1–4"]},
    {"session": 3, "unit": "1", "pages": "13–15", "topics": ["the alphabet: listen, repeat, spell your name (p.13 ex. 6–7)", "the accents: aigu, grave, circonflexe", "-er verbs: aimer, regarder, danser (préférer → je préfère)", "negation ne … pas (n' before a vowel)", "questions: intonation and est-ce que", "singular and plural of nouns; no article before names", "definite article le, la, l', les"]},
    {"session": 4, "unit": "1", "pages": "16–17", "topics": ["dialogue Bizarre ! in an architects' office (TGV or plane, j'aime bien, je déteste)", "vocabulary of the dialogue", "learn every noun with its article", "Workbook unit 1, ex. 5–17"]},
    {"session": 5, "unit": "2", "pages": "18–19", "topics": ["dialogue Le champion est infirmier (a race: name, job, city)", "Qu'est-ce que vous faites dans la vie ? / Vous habitez où ?", "reading Deux champions (cities, countries, jobs)", "numbers (Des chiffres et des nombres, p.19)"]},
    {"session": 6, "unit": "2", "pages": "20–23", "topics": ["asking about identity: Vous vous appelez comment ? Vous habitez où ? Qu'est-ce que vous faites dans la vie ? (and the tu forms)", "être in the present (all persons) + noun or adjective", "-er verbs in the present, all persons: habiter, préférer, aimer, travailler", "conjugation websites and apps", "indefinite article un, une, des; indefinite vs definite"]},
    {"session": 7, "unit": "2", "pages": "24–27", "topics": ["Dialogue A: registration day at university (spelling a name, étudiant en …)", "Dialogue B: at a café terrace (la fac, faire un stage en informatique, c'est intéressant)", "prepositions in set phrases", "review (bilan) of units 1–2, p.26–27; Workbook unit 2"]},
    {"session": 8, "unit": "3", "pages": "28–30", "topics": ["La fête de la musique (I) and (II): ça va, je te présente, avec ma femme, il fait beau et chaud, ce sont tes enfants ? ils ont quel âge ?", "avoir expressions: j'ai soif / faim / chaud / froid, j'ai 30 ans", "La météo: Nous sommes le combien ? inversion in questions, voici", "weather: il fait beau / mauvais / chaud / froid, il pleut, 16 degrés, north/south/east/west; forecast words", "days of the week", "numbers 0–100"]},
    {"session": 9, "unit": "3", "pages": "31", "topics": ["the family: une famille, les grands-parents, le couple, le mari, la femme, les parents, le fils, la fille, les amis, les voisins (p.31 ex. 1)", "la femme / le mari, la fille / le fils / le garçon", "habiter rue …", "La famille française en chiffres", "Les présentations: je te présente / je vous présente, voilà mon frère, c'est vous ?", "avoir in the present (possession, age, physical state)", "possessive adjectives mon, ma, mes / ton, ta, tes / son, sa, ses"]},
    {"session": 10, "unit": "3", "pages": "32–35", "topics": ["de + article: du, de la, de l', des", "Dialogue A: after a conference in Brussels (québécoise, mon accent, économiste, seule, j'ai faim, moi aussi)", "uses of c'est / ce sont", "Dialogue B: TV weather and a surprise fax (fatigué, téléphone à ta mère, je vais au bureau)", "saying the date: Aujourd'hui, c'est mardi 5 juillet", "Workbook unit 3"]},
    {"session": 11, "unit": "4", "pages": "36–38", "topics": ["Un coup de téléphone: où est-ce que tu es ? je cherche un hôtel, c'est gentil", "Rendez-vous à la maison: giving directions (à droite, à gauche, tout droit, traverser, tourner)", "Un message: a short note (cher, j'arrive à la gare, rendez-vous aux arrivées, bises)", "Je voudrais un rendez-vous: at the doctor's office by phone (quand, libre, numéro de téléphone)", "Quelle heure est-il ? telling the time"]},
    {"session": 12, "unit": "4", "pages": "39–41", "topics": ["moments of the day: le matin, midi, l'après-midi, le soir, minuit", "à + article: au, à la, à l', aux", "the imperative of -er verbs (affirmative and negative)", "aller and prendre (present and imperative, their many meanings)", "questions with où and quand (three forms)", "être + job or adjective, être + preposition", "possessive adjectives notre, votre, leur / nos, vos, leurs", "Workbook unit 4"]},
    {"session": 13, "unit": "4", "pages": "42–46", "topics": ["Dialogue A: by a fountain (il est cinq heures, j'ai rendez-vous avec …, je fais mes devoirs, avec qui ? c'est un secret)", "il est assis / elle est assise; salut = hello and goodbye", "Dialogue B: the new cultural centre and a fax (regarde mon projet, prends le TGV pour Paris, près de, un ami d'enfance, comment il sait ?)", "Civilisation p.44–46"]},
    {"session": 14, "unit": "5", "pages": "47–51", "topics": ["Unit 5 overview: at the restaurant, inviting someone home, proposals, meals, pas de, manger / boire / venir, quel, on = nous", "Qu'est-ce que vous mangez ? sweet or savoury (p.48)", "Au restaurant: asking for the menu, ordering the dish of the day, asking for the bill", "Le Bistrot du Port: a menu (starters, main course, cheese, dessert) and customers' comments", "Au soleil de Provence: a restaurant listening"]},
    {"session": 15, "unit": "5", "pages": "52–55", "topics": ["indefinite quantity: partitive du, de la, de l', des; un morceau de, une tranche de, un litre de", "verbs often followed by the partitive", "zero quantity: ne … pas de", "questions with quel, quelle, quels, quelles", "stressed pronouns moi, toi, lui, elle, nous, vous, eux, elles; chez moi; avec / sans", "manger, boire, venir (and voyager)", "the pronoun on", "Dialogue A: Chez Martine café-restaurant in Toulouse; Dialogue B: at home (gâteau, ma ligne, les devoirs, personne !)", "Workbook unit 5"]},
    {"session": 16, "unit": "6", "pages": "56–58", "topics": ["Unit 6 overview: saying you are ill, talking to a doctor, giving orders and advice; the body, sports, quantity; faire, passé composé with avoir, combien de, en", "Ça ne va pas ? avoir mal à / au / aux + body part (first look at the passé composé: j'ai fait, j'ai mangé)", "Chez le médecin: Asseyez-vous, je ne me sens pas bien, j'ai de la fièvre, ouvrez la bouche, c'est la grippe, prenez deux comprimés", "Quel sport pour quel âge ? faire du / de la + sport; il faut"]},
    {"session": 17, "unit": "6", "pages": "59–60", "topics": ["quantity: un peu de, assez de, beaucoup de, trop de, pas assez de (je ne suis pas en forme)", "faire and dire (present and imperative); faire de la marche, du judo", "the past participle: -er → -é, and avoir → eu, être → été, dire → dit, faire → fait, boire → bu, prendre → pris, pleuvoir → plu, il faut → il a fallu", "the human body", "passé composé with avoir, affirmative and negative (regarder, dire, avoir)"]},
    {"session": 18, "unit": "6", "pages": "61–63", "topics": ["the pronoun en: replaces du / de la / des + noun, pas de, quantities (beaucoup de, un kilo de, un verre de), numbers, combien de", "Dialogue A: in a gym (on étire le dos, levez la tête, courage, il faut souffrir pour être belle)", "Dialogue B: at Martine's (je ne peux pas bouger, vous avez fait du sport ? j'en fais toujours, du judo !)"]},
    {"session": 19, "unit": "7", "pages": "64–68", "topics": ["review (bilan) of unit 6, p.64–65; Workbook unit 6", "Unit 7 overview: advice, opinion, finding your way in a building; colours, clothes; ce / cet / cette / ces; beaucoup, très, trop, assez; je pense que; acheter, payer, finir", "Des goûts et des couleurs: colours and fashion advice (à la mode, brun / blond / roux, choisissez)", "Le plaisir de choisir: giving an opinion (à mon avis, je pense que, je ne suis pas d'accord)", "Dans un grand magasin: departments and directions (le rayon, au sous-sol, au premier étage, en face de, à côté de, derrière)", "N'achetez pas sans essayer: trying clothes (trop grande, plus petite, le jaune vous va bien)"]},
    {"session": 20, "unit": "7", "pages": "69–70", "topics": ["clothes for men and women", "size and shoe size: Quelle est votre taille / pointure ?", "asking the price and paying; saying where things are (derrière, devant, à côté de, sur, sous, dans, en face de, entre)", "demonstratives ce, cet, cette, ces", "choisir and finir (present and passé composé)", "acheter and payer", "the subordinate clause: je pense que …"]},
    {"session": 21, "unit": "7", "pages": "71–73", "topics": ["ordinal numbers: premier / première, deuxième, troisième … dernier", "beaucoup, très, trop, assez (with a verb or an adjective)", "indirect object pronouns me, te, lui, nous, vous, leur (Cette veste vous va bien)", "Dialogue A: in a men's boutique (je peux essayer ? la cabine, il est trop court, il est à combien ?)", "Dialogue B: at Martine's (j'en ai par-dessus la tête, cette robe noire, une surprise jeudi)", "other negations: ne … personne, rien, plus, jamais, aucun(e)", "Workbook unit 7"]},
    {"session": 22, "unit": "8", "pages": "72–76", "topics": ["exercises p.72–73 (unit 7 dialogues)", "Unit 8 overview: taking the train, talking about holidays and tastes; days, week, en avance; partir, descendre", "À la gare de Toulouse: station announcements (terminus, tous les voyageurs descendent, correspondance pour …, départ, voie C)", "Avant le départ: timetable at the information desk (vous voulez partir quand ? vous devez changer à Bordeaux, un train direct)", "Au guichet: buying a return ticket (un billet aller-retour, première ou seconde classe)", "Enquête: vos vacances (what people like to do on holiday)"]},
    {"session": 23, "unit": "8", "pages": "77–79", "topics": ["Les loisirs: what do you do during your holidays?", "the adjective tout, toute, tous, toutes", "frequency: tous les jours, toutes les semaines, souvent, rarement, jamais", "partir, descendre, sortir", "pouvoir, vouloir, devoir + infinitive; je voudrais", "passé composé with être (the 14 verbs, agreement)", "time expressions: hier / aujourd'hui, le week-end dernier / ce week-end, la semaine dernière / cette semaine …", "adjectives: agreement and colours"]},
    {"session": 24, "unit": "8", "pages": "80–84", "topics": ["Dialogue A: Vive les vacances ! (un voyage organisé, une croisière, un club de vacances, une agence de voyages, ennuyeux; exclamations Quel dommage ! Quelle surprise ! Quelle chance !)", "Dialogue B: at Martine's (demain je pars pour Paris, un ami d'enfance, il m'a donné rendez-vous dans un palace, j'offre la tournée, elle est partie au bout du monde)", "Civilisation p.82–84; Workbook unit 8", "end of term: self-test quiz"]},
]


def sessions_for_unit(unit: str) -> list[dict[str, Any]]:
    return [s for s in A1_TERM_SESSIONS if s["unit"] == str(unit)]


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
