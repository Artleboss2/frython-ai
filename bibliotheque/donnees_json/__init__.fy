"""Paquet donnees_json : analyser et produire du JSON en Frython pur.

Inspiré du module Python « json ». Aucun module externe, aucun accès fichier
ni réseau : toutes les fonctions travaillent sur des chaînes de caractères.

Utilisation :
    importer donnees_json
    donnees = donnees_json.analyser('{"nom": "Alice", "scores": [12, 15]}')
    afficher(donnees_json.formater(donnees))
"""


def _est_chiffre(c):
    code = ordinal(c)
    retourner code >= 48 et code <= 57


def _valeur_hex(c):
    code = ordinal(c)
    si code >= 48 et code <= 57:
        retourner code - 48
    si code >= 65 et code <= 70:
        retourner code - 55
    si code >= 97 et code <= 102:
        retourner code - 87
    retourner -1


def _erreur(message, position):
    lever ErreurValeur("JSON invalide : " + message + " (position " + chaine(position) + ")")


def _hex4(code):
    chiffres = "0123456789abcdef"
    retourner (chiffres[(code // 4096) % 16]
            + chiffres[(code // 256) % 16]
            + chiffres[(code // 16) % 16]
            + chiffres[code % 16])


classe _Analyseur:
    def __init__(soi, texte):
        soi.texte = texte
        soi.caracteres = liste(texte)
        soi.position = 0
        soi.taille = longueur(texte)

    def _sauter_espaces(soi):
        tantque soi.position < soi.taille et soi.caracteres[soi.position] dans " \t\r\n":
            soi.position += 1

    def _lire_code_hex(soi, nombre):
        code = 0
        pour i dans intervalle(nombre):
            si soi.position >= soi.taille:
                _erreur("chiffre hexadécimal attendu", soi.position)
            valeur = _valeur_hex(soi.caracteres[soi.position])
            si valeur < 0:
                _erreur("chiffre hexadécimal attendu", soi.position)
            code = code * 16 + valeur
            soi.position += 1
        retourner code

    def _lire_chaine(soi):
        soi.position += 1
        morceaux = []
        tantque soi.position < soi.taille:
            c = soi.caracteres[soi.position]
            si c == '"':
                soi.position += 1
                retourner "".joindre(morceaux)
            si c == "\\":
                soi.position += 1
                si soi.position >= soi.taille:
                    _erreur("chaîne non terminée", soi.position)
                echappe = soi.caracteres[soi.position]
                si echappe == '"':
                    morceaux.ajouter('"')
                sinonsi echappe == "\\":
                    morceaux.ajouter("\\")
                sinonsi echappe == "/":
                    morceaux.ajouter("/")
                sinonsi echappe == "b":
                    morceaux.ajouter(caractere(8))
                sinonsi echappe == "f":
                    morceaux.ajouter(caractere(12))
                sinonsi echappe == "n":
                    morceaux.ajouter("\n")
                sinonsi echappe == "r":
                    morceaux.ajouter("\r")
                sinonsi echappe == "t":
                    morceaux.ajouter("\t")
                sinonsi echappe == "u":
                    soi.position += 1
                    code = soi._lire_code_hex(4)
                    morceaux.ajouter(caractere(code))
                    continuer
                sinon:
                    _erreur("échappement inconnu", soi.position)
                soi.position += 1
            sinon:
                si ordinal(c) < 32:
                    _erreur("caractère de contrôle dans une chaîne", soi.position)
                morceaux.ajouter(c)
                soi.position += 1
        _erreur("chaîne non terminée", soi.position)
        retourner ""

    def _lire_nombre(soi):
        debut = soi.position
        si soi.position < soi.taille et soi.caracteres[soi.position] == "-":
            soi.position += 1
        si soi.position >= soi.taille ou non _est_chiffre(soi.caracteres[soi.position]):
            _erreur("nombre attendu", debut)
        si soi.caracteres[soi.position] == "0":
            soi.position += 1
            si soi.position < soi.taille et _est_chiffre(soi.caracteres[soi.position]):
                _erreur("zéro en tête interdit", debut)
        sinon:
            tantque soi.position < soi.taille et _est_chiffre(soi.caracteres[soi.position]):
                soi.position += 1
        est_decimal = Faux
        si soi.position < soi.taille et soi.caracteres[soi.position] == ".":
            est_decimal = Vrai
            soi.position += 1
            si soi.position >= soi.taille ou non _est_chiffre(soi.caracteres[soi.position]):
                _erreur("chiffres attendus après le point", soi.position)
            tantque soi.position < soi.taille et _est_chiffre(soi.caracteres[soi.position]):
                soi.position += 1
        si soi.position < soi.taille et (soi.caracteres[soi.position] == "e" ou soi.caracteres[soi.position] == "E"):
            est_decimal = Vrai
            soi.position += 1
            si soi.position < soi.taille et (soi.caracteres[soi.position] == "+" ou soi.caracteres[soi.position] == "-"):
                soi.position += 1
            si soi.position >= soi.taille ou non _est_chiffre(soi.caracteres[soi.position]):
                _erreur("exposant invalide", soi.position)
            tantque soi.position < soi.taille et _est_chiffre(soi.caracteres[soi.position]):
                soi.position += 1
        morceau = "".joindre(soi.caracteres[debut:soi.position])
        essayer:
            si est_decimal:
                retourner decimal(morceau)
            retourner entier(morceau)
        sauf ErreurValeur:
            _erreur("nombre invalide", debut)
        retourner 0

    def _lire_tableau(soi):
        soi.position += 1
        soi._sauter_espaces()
        resultat = []
        si soi.position < soi.taille et soi.caracteres[soi.position] == "]":
            soi.position += 1
            retourner resultat
        tantque Vrai:
            soi._sauter_espaces()
            resultat.ajouter(soi._lire_valeur())
            soi._sauter_espaces()
            si soi.position >= soi.taille:
                _erreur("tableau non terminé", soi.position)
            c = soi.caracteres[soi.position]
            si c == "]":
                soi.position += 1
                retourner resultat
            si c == ",":
                soi.position += 1
                soi._sauter_espaces()
                si soi.position < soi.taille et soi.caracteres[soi.position] == "]":
                    _erreur("virgule finale interdite", soi.position)
                continuer
            _erreur("virgule ou crochet fermant attendu", soi.position)
        retourner resultat

    def _lire_objet(soi):
        soi.position += 1
        soi._sauter_espaces()
        resultat = {}
        si soi.position < soi.taille et soi.caracteres[soi.position] == "}":
            soi.position += 1
            retourner resultat
        tantque Vrai:
            soi._sauter_espaces()
            si soi.position >= soi.taille ou soi.caracteres[soi.position] != '"':
                _erreur("clé de chaîne attendue", soi.position)
            cle = soi._lire_chaine()
            soi._sauter_espaces()
            si soi.position >= soi.taille ou soi.caracteres[soi.position] != ":":
                _erreur("deux-points attendu", soi.position)
            soi.position += 1
            soi._sauter_espaces()
            resultat[cle] = soi._lire_valeur()
            soi._sauter_espaces()
            si soi.position >= soi.taille:
                _erreur("objet non terminé", soi.position)
            c = soi.caracteres[soi.position]
            si c == "}":
                soi.position += 1
                retourner resultat
            si c == ",":
                soi.position += 1
                soi._sauter_espaces()
                si soi.position < soi.taille et soi.caracteres[soi.position] == "}":
                    _erreur("virgule finale interdite", soi.position)
                continuer
            _erreur("virgule ou accolade fermante attendue", soi.position)
        retourner resultat

    def _lire_litteral(soi, mot, valeur):
        fin = soi.position + longueur(mot)
        si fin <= soi.taille et "".joindre(soi.caracteres[soi.position:fin]) == mot:
            soi.position = fin
            retourner valeur
        _erreur("valeur attendue", soi.position)

    def _lire_valeur(soi):
        soi._sauter_espaces()
        si soi.position >= soi.taille:
            _erreur("valeur attendue", soi.position)
        c = soi.caracteres[soi.position]
        si c == "{":
            retourner soi._lire_objet()
        si c == "[":
            retourner soi._lire_tableau()
        si c == '"':
            retourner soi._lire_chaine()
        si c == "t":
            retourner soi._lire_litteral("true", Vrai)
        si c == "f":
            retourner soi._lire_litteral("false", Faux)
        si c == "n":
            retourner soi._lire_litteral("null", Rien)
        si c == "-" ou _est_chiffre(c):
            retourner soi._lire_nombre()
        _erreur("caractère inattendu", soi.position)
        retourner Rien

    def analyser(soi):
        soi._sauter_espaces()
        si soi.position >= soi.taille:
            _erreur("texte vide", soi.position)
        valeur = soi._lire_valeur()
        soi._sauter_espaces()
        si soi.position < soi.taille:
            _erreur("caractère inattendu après la valeur", soi.position)
        retourner valeur


def _echapper_chaine(texte):
    morceaux = []
    pour c dans texte:
        code = ordinal(c)
        si c == '"':
            morceaux.ajouter('\\"')
        sinonsi c == "\\":
            morceaux.ajouter("\\\\")
        sinonsi c == "\n":
            morceaux.ajouter("\\n")
        sinonsi c == "\r":
            morceaux.ajouter("\\r")
        sinonsi c == "\t":
            morceaux.ajouter("\\t")
        sinonsi code == 8:
            morceaux.ajouter("\\b")
        sinonsi code == 12:
            morceaux.ajouter("\\f")
        sinonsi code < 32:
            morceaux.ajouter("\\u" + _hex4(code))
        sinon:
            morceaux.ajouter(c)
    retourner "".joindre(morceaux)


def _encoder_compact(valeur):
    genre = type(valeur)
    si genre == type(Rien):
        retourner "null"
    si genre == type(Vrai):
        si valeur:
            retourner "true"
        retourner "false"
    si genre == type(0) ou genre == type(0.0):
        retourner chaine(valeur)
    si genre == type(""):
        retourner '"' + _echapper_chaine(valeur) + '"'
    si genre == type([]):
        morceaux = []
        pour element dans valeur:
            morceaux.ajouter(_encoder_compact(element))
        retourner "[" + ",".joindre(morceaux) + "]"
    si genre == type({}):
        morceaux = []
        pour cle dans valeur.cles():
            si type(cle) != type(""):
                lever ErreurType("JSON : les clés d'un objet doivent être des chaînes")
            morceaux.ajouter(_encoder_compact(cle) + ":" + _encoder_compact(valeur[cle]))
        retourner "{" + ",".joindre(morceaux) + "}"
    lever ErreurType("JSON : type non sérialisable « " + chaine(genre) + " »")


def _encoder_joli(valeur, pas, niveau):
    genre = type(valeur)
    si genre != type([]) et genre != type({}):
        retourner _encoder_compact(valeur)
    si pas == 0:
        retourner _encoder_compact(valeur)
    marge = " " * (pas * niveau)
    marge_interne = " " * (pas * (niveau + 1))
    si genre == type([]):
        si longueur(valeur) == 0:
            retourner "[]"
        morceaux = []
        pour element dans valeur:
            morceaux.ajouter(marge_interne + _encoder_joli(element, pas, niveau + 1))
        retourner "[\n" + ",\n".joindre(morceaux) + "\n" + marge + "]"
    si longueur(valeur) == 0:
        retourner "{}"
    morceaux = []
    pour cle dans valeur.cles():
        si type(cle) != type(""):
            lever ErreurType("JSON : les clés d'un objet doivent être des chaînes")
        morceaux.ajouter(marge_interne + _encoder_compact(cle) + ": " + _encoder_joli(valeur[cle], pas, niveau + 1))
    retourner "{\n" + ",\n".joindre(morceaux) + "\n" + marge + "}"


def analyser(texte):
    """Analyse un texte JSON et renvoie la valeur Frython correspondante."""
    si type(texte) != type(""):
        lever ErreurType("analyser attend une chaîne de caractères")
    retourner _Analyseur(texte).analyser()


def vers_texte(valeur):
    """Produit un texte JSON compact (sans espaces inutiles)."""
    retourner _encoder_compact(valeur)


def formater(valeur, indentation=2):
    """Produit un texte JSON indenté et lisible."""
    si type(indentation) != type(0) ou indentation < 0:
        lever ErreurValeur("l'indentation doit être un entier positif ou nul")
    retourner _encoder_joli(valeur, indentation, 0)


def valider(texte):
    """Renvoie Vrai si le texte est un JSON valide, Faux sinon."""
    essayer:
        analyser(texte)
        retourner Vrai
    sauf ErreurValeur:
        retourner Faux
    sauf ErreurType:
        retourner Faux
