"""Paquet traitement_texte : préparation de texte français en Frython pur.

Inspiré de NLTK (tokenisation, mots vides, racinisation légère) et de spaCy
(normalisation, pipeline de caractéristiques). Aucun module externe, aucun
accès fichier ni réseau : toutes les fonctions travaillent sur des chaînes.

Utilisation :
    importer traitement_texte
    afficher(traitement_texte.mots("Les paquets Frython sont géniaux !"))
    afficher(traitement_texte.racine("installations"))
"""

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
    "’": "'", "‘": "'", "‑": "-", "–": "-", "—": "-"
}

_MOTS_VIDES = [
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
    "meme", "memes", "il", "elle", "ils", "elles", "je"
]

# Suffixes du français, du plus long au plus court. La racinisation est
# volontairement légère : elle ne sert qu'à rapprocher les variantes
# (installer / installation / installations -> install).
_SUFFIXES = [
    "issements", "issement", "ations", "ation", "ateurs", "ateur",
    "ements", "ement", "ables", "able", "ibles", "ible", "iques", "ique",
    "istes", "iste", "ances", "ance", "ences", "ence", "euses", "euse",
    "tions", "tion", "ites", "ite", "ives", "ive",
    "ifs", "if", "ees", "ee", "es", "er", "ez", "s", "x", "e"
]


def sans_accents(texte):
    """Retourne le texte sans accents ni ligatures (casse des lettres non accentuées conservée)."""
    sortie = []
    pour c dans texte:
        petit = c.minuscule()
        si petit dans _ACCENTS:
            sortie.ajouter(_ACCENTS[petit])
        sinon:
            sortie.ajouter(c)
    retourner "".joindre(sortie)


def normaliser(texte):
    """Minuscules, sans accents, ponctuation remplacée par des espaces.

    Les apostrophes, tirets et tirets bas deviennent des espaces ; seuls les
    lettres non accentuées et les chiffres sont conservés ; les espaces
    multiples sont réduits à un seul.
    """
    t = sans_accents(texte).minuscule()
    t = t.remplacer("'", " ").remplacer("_", " ").remplacer("-", " ")
    morceaux = []
    courant = []
    pour c dans t:
        code = ordinal(c)
        si (code >= 97 et code <= 122) ou (code >= 48 et code <= 57):
            courant.ajouter(c)
        sinon:
            si longueur(courant) > 0:
                morceaux.ajouter("".joindre(courant))
                courant = []
    si longueur(courant) > 0:
        morceaux.ajouter("".joindre(courant))
    retourner " ".joindre(morceaux)


def mots(texte):
    """Découpe le texte normalisé en mots (liste de jetons minuscules)."""
    normalise = normaliser(texte)
    si longueur(normalise) == 0:
        retourner []
    retourner normalise.diviser()


def mots_vides():
    """Retourne la liste des mots vides français utilisés par le paquet."""
    retourner _MOTS_VIDES.copier()


def sans_mots_vides(liste_mots):
    """Retire les mots vides d'une liste de jetons."""
    arret = {}
    pour m dans _MOTS_VIDES:
        arret[m] = Vrai
    resultat = []
    pour m dans liste_mots:
        si (m dans arret) == Faux:
            resultat.ajouter(m)
    retourner resultat


def racine(mot):
    """Racinisation légère d'un mot français (minuscules, sans accents).

    Exemples : « installations » -> « install », « paquets » -> « paquet »,
    « réponses » et « réponse » -> « repon ».
    """
    m = normaliser(mot)
    si longueur(m) == 0 ou m.trouver(" ") >= 0:
        retourner m
    tantque longueur(m) > 3:
        trouve = Faux
        pour suffixe dans _SUFFIXES:
            n = longueur(suffixe)
            si longueur(m) > n et m[longueur(m) - n:] == suffixe:
                candidat = m[:longueur(m) - n]
                si longueur(candidat) >= 3:
                    m = candidat
                    trouve = Vrai
                    casser
        si trouve == Faux:
            casser
    retourner m


def mots_cles(texte):
    """Racines des mots du texte, sans mots vides (ordre conservé).

    Sert de termes d'indexation pour la recherche et la classification.
    """
    resultat = []
    pour m dans sans_mots_vides(mots(texte)):
        r = racine(m)
        si longueur(r) >= 2:
            resultat.ajouter(r)
    retourner resultat


def ngrammes(liste_mots, n=2):
    """Retourne les n-grammes de mots, séparés par des espaces."""
    resultat = []
    si n <= 0:
        retourner resultat
    i = 0
    tantque i + n <= longueur(liste_mots):
        partie = []
        j = 0
        tantque j < n:
            partie.ajouter(liste_mots[i + j])
            j += 1
        resultat.ajouter(" ".joindre(partie))
        i += 1
    retourner resultat


def caracteristiques(texte, options=Rien):
    """Caractéristiques binaires d'un texte pour la classification.

    Retourne une liste sans doublon, dans l'ordre d'apparition :
      - mots normalisés (ex. « paquet ») ;
      - radicaux précédés de « # » (ex. « #paquet ») ;
      - bigrammes précédés de « 2: » (ex. « 2:creer paquet »).

    Options (dictionnaire, toutes facultatives) :
      - « radicaux » : Vrai par défaut ;
      - « bigrammes » : Vrai par défaut ;
      - « sans_mots_vides » : Faux par défaut.
    """
    opts = {"radicaux": Vrai, "bigrammes": Vrai, "sans_mots_vides": Faux}
    si options != Rien:
        pour cle dans options.cles():
            opts[cle] = options[cle]
    liste_mots = mots(texte)
    si opts["sans_mots_vides"] == Vrai:
        liste_mots = sans_mots_vides(liste_mots)
    vues = {}
    resultat = []
    pour m dans liste_mots:
        si (m dans vues) == Faux:
            vues[m] = Vrai
            resultat.ajouter(m)
    si opts["radicaux"] == Vrai:
        pour m dans liste_mots:
            cle = "#" + racine(m)
            si (cle dans vues) == Faux:
                vues[cle] = Vrai
                resultat.ajouter(cle)
    si opts["bigrammes"] == Vrai et longueur(liste_mots) >= 2:
        pour g dans ngrammes(liste_mots, 2):
            cle = "2:" + g
            si (cle dans vues) == Faux:
                vues[cle] = Vrai
                resultat.ajouter(cle)
    retourner resultat
