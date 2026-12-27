# -*- coding: utf-8 -*-
"""Traitement de texte français côté Python (outils uniquement).

Reproduit exactement les fonctions du paquet Frython traitement_texte :
normalisation, mots vides, racinisation légère et caractéristiques. Sert aux
outils de génération et au script d'entraînement Colab pour que les données
produites côté Python correspondent à ce que lit Frya côté Frython.
"""
import unicodedata

_ACCENTS = {
    "à": "a", "á": "a", "â": "a", "ã": "a", "ä": "a", "å": "a",
    "ç": "c",
    "è": "e", "é": "e", "ê": "e", "ë": "e",
    "ì": "i", "í": "i", "î": "i", "ï": "i",
    "ñ": "n",
    "ò": "o", "ó": "o", "ô": "o", "õ": "o", "ö": "o",
    "ù": "u", "ú": "u", "û": "u", "ü": "u",
    "ý": "y", "ÿ": "y",
    "œ": "oe", "æ": "ae",
    "’": "'", "‘": "'", "‑": "-", "–": "-", "—": "-",
}

MOTS_VIDES = [
    "a", "au", "aux", "avec", "ce", "ces", "cet", "cette", "dans", "de",
    "des", "du", "en", "et", "la", "le", "les", "leur", "leurs", "lui",
    "ma", "mais", "me", "mes", "moi", "mon", "ne", "nos", "notre", "nous",
    "on", "ou", "par", "pas", "pour", "sa", "se", "ses", "son", "sur",
    "ta", "te", "tes", "toi", "ton", "tu", "un", "une", "vos", "votre",
    "vous", "c", "d", "j", "l", "m", "n", "qu", "s", "t", "y",
    "est", "sont", "es", "suis", "sommes", "etes", "etait", "etaient",
    "ete", "ai", "as", "avons", "avez", "ont", "avoir", "etre",
    "plus", "moins", "tres", "bien", "donc", "alors", "aussi", "comme",
    "sans", "sous", "entre", "vers", "chez", "lors", "ceci", "cela", "ca",
    "encore", "deja", "tout", "tous", "toute", "toutes", "autre", "autres",
    "meme", "memes", "il", "elle", "ils", "elles", "je",
]
_ARRET = set(MOTS_VIDES)

_SUFFIXES = [
    "issements", "issement", "ations", "ation", "ateurs", "ateur",
    "ements", "ement", "ables", "able", "ibles", "ible", "iques", "ique",
    "istes", "iste", "ances", "ance", "ences", "ence", "euses", "euse",
    "tions", "tion", "ites", "ite", "ives", "ive",
    "ifs", "if", "ees", "ee", "es", "er", "ez", "s", "x", "e",
]


def sans_accents(texte):
    """Retire les accents (mêmes règles que traitement_texte.sans_accents)."""
    sortie = []
    for c in texte:
        petit = c.lower()
        if petit in _ACCENTS:
            sortie.append(_ACCENTS[petit])
        else:
            sortie.append(c)
    return "".join(sortie)


def normaliser(texte):
    """Minuscules, sans accents, seuls a-z et 0-9, espaces simples."""
    t = sans_accents(texte).lower()
    t = t.replace("'", " ").replace("_", " ").replace("-", " ")
    morceaux = []
    courant = []
    for c in t:
        o = ord(c)
        if (97 <= o <= 122) or (48 <= o <= 57):
            courant.append(c)
        elif courant:
            morceaux.append("".join(courant))
            courant = []
    if courant:
        morceaux.append("".join(courant))
    return " ".join(morceaux)


def mots(texte):
    n = normaliser(texte)
    return n.split() if n else []


def sans_mots_vides(liste):
    return [m for m in liste if m not in _ARRET]


def racine(mot):
    """Racinisation légère identique à traitement_texte.racine."""
    m = normaliser(mot)
    if not m or " " in m:
        return m
    while len(m) > 3:
        trouve = False
        for suffixe in _SUFFIXES:
            n = len(suffixe)
            if len(m) > n and m[len(m) - n:] == suffixe:
                candidat = m[:len(m) - n]
                if len(candidat) >= 3:
                    m = candidat
                    trouve = True
                    break
        if not trouve:
            break
    return m


def mots_cles(texte):
    """Racines des mots du texte, sans mots vides, longueur >= 2."""
    return [r for r in (racine(m) for m in sans_mots_vides(mots(texte))) if len(r) >= 2]


def ngrammes(liste, n=2):
    if n <= 0:
        return []
    return [" ".join(liste[i:i + n]) for i in range(0, len(liste) - n + 1)]


def caracteristiques(texte, radicaux=True, bigrammes=True, sans_vides=False):
    """Caractéristiques binaires identiques à traitement_texte.caracteristiques."""
    liste = mots(texte)
    if sans_vides:
        liste = sans_mots_vides(liste)
    vues = set()
    resultat = []
    for m in liste:
        if m not in vues:
            vues.add(m)
            resultat.append(m)
    if radicaux:
        for m in liste:
            cle = "#" + racine(m)
            if cle not in vues:
                vues.add(cle)
                resultat.append(cle)
    if bigrammes and len(liste) >= 2:
        for g in ngrammes(liste, 2):
            cle = "2:" + g
            if cle not in vues:
                vues.add(cle)
                resultat.append(cle)
    return resultat


def sans_accents_unicode(texte):
    """Normalisation simple pour comparer des textes (outils)."""
    t = unicodedata.normalize("NFKD", texte.lower()).encode("ascii", "ignore").decode()
    return " ".join(t.split())
