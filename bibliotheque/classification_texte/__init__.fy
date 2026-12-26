"""Paquet classification_texte : classifieur de texte en Frython pur.

Inspiré de scikit-learn : régression logistique multinomiale entraînée par
descente de gradient stochastique (SGD), sur des caractéristiques binaires
creuses produites par traitement_texte. Aucun module externe, aucun accès
fichier ni réseau.

Utilisation :
    importer classification_texte
    modele = classification_texte.entrainer(
        ["bonjour", "merci beaucoup", "au revoir"],
        ["salutation", "remerciement", "au_revoir"]
    )
    afficher(modele.predire("salut"))
    donnees = modele.vers_dict()
    copie = classification_texte.charger(donnees)
"""

importer traitement_texte, mathématiques

FORMAT_MODELE = "frython-ai/classifieur-texte"
VERSION_FORMAT = 1


def _options_par_defaut():
    retourner {
        "iterations": 80,
        "taux": 0.5,
        "l2": 0.0001,
        "graine": 42,
        "frequence_min": 1,
        "radicaux": Vrai,
        "bigrammes": Vrai,
        "sans_mots_vides": Faux
    }


def _melanger(indices, graine):
    """Mélange de Fisher-Yates déterministe (générateur congruentiel)."""
    etat = graine
    i = longueur(indices) - 1
    tantque i > 0:
        etat = (etat * 1103515245 + 12345) % 2147483648
        j = etat % (i + 1)
        tmp = indices[i]
        indices[i] = indices[j]
        indices[j] = tmp
        i -= 1
    retourner indices


def _exp(x):
    si x < -30.0:
        retourner 0.0
    si x > 30.0:
        retourner 1096570571301.0
    retourner 2.718281828459045 ** x


def _softmax(scores):
    """Softmax stable : retourne une liste de probabilités."""
    maxi = scores[0]
    pour s dans scores:
        si s > maxi:
            maxi = s
    sommes = []
    total = 0.0
    pour s dans scores:
        valeur = _exp(s - maxi)
        sommes.ajouter(valeur)
        total += valeur
    probabilites = []
    pour v dans sommes:
        probabilites.ajouter(v / total)
    retourner probabilites


def diviser_donnees(textes, etiquettes, proportion_test=0.2, graine=42):
    """Sépare un jeu de données en entraînement et test (mélange déterministe).

    Retourne {"entrainement": {"textes": [...], "etiquettes": [...]},
              "test": {...}}.
    """
    si longueur(textes) != longueur(etiquettes):
        lever ErreurValeur("textes et etiquettes doivent avoir la même longueur")
    n = longueur(textes)
    si n == 0:
        lever ErreurValeur("jeu de données vide")
    indices = []
    pour i dans intervalle(n):
        indices.ajouter(i)
    _melanger(indices, graine)
    nb_test = entier(n * proportion_test)
    si proportion_test > 0.0 et nb_test == 0:
        nb_test = 1
    si nb_test >= n:
        nb_test = n - 1
    si nb_test < 0:
        nb_test = 0
    entrainement = {"textes": [], "etiquettes": []}
    test = {"textes": [], "etiquettes": []}
    pour i dans intervalle(n):
        position = indices[i]
        si i < nb_test:
            test["textes"].ajouter(textes[position])
            test["etiquettes"].ajouter(etiquettes[position])
        sinon:
            entrainement["textes"].ajouter(textes[position])
            entrainement["etiquettes"].ajouter(etiquettes[position])
    retourner {"entrainement": entrainement, "test": test}


class ClassifieurTexte:
    """Régression logistique multinomiale creuse pour textes courts."""

    def __init__(soi, options=Rien):
        soi.options = _options_par_defaut()
        si options != Rien:
            pour cle dans options.cles():
                soi.options[cle] = options[cle]
        soi.classes = []
        soi.vocabulaire = []
        soi.index = {}
        soi.poids = []
        soi.biais = []
        soi.pertes = []
        soi.nb_exemples = 0
        soi.entraine = Faux

    def _caracteristiques(soi, texte):
        retourner traitement_texte.caracteristiques(texte, {
            "radicaux": soi.options["radicaux"],
            "bigrammes": soi.options["bigrammes"],
            "sans_mots_vides": soi.options["sans_mots_vides"]
        })

    def entrainer(soi, textes, etiquettes):
        """Entraîne le modèle sur des textes et leurs étiquettes."""
        si longueur(textes) != longueur(etiquettes):
            lever ErreurValeur("textes et etiquettes doivent avoir la même longueur")
        n = longueur(textes)
        si n == 0:
            lever ErreurValeur("aucun exemple d'entraînement")
        vues_classes = {}
        pour e dans etiquettes:
            si (e dans vues_classes) == Faux:
                vues_classes[e] = Vrai
        classes = vues_classes.cles()
        classes.trier()
        si longueur(classes) < 2:
            lever ErreurValeur("il faut au moins deux classes pour entraîner un classifieur")
        classe_vers_indice = {}
        i = 0
        tantque i < longueur(classes):
            classe_vers_indice[classes[i]] = i
            i += 1
        # Caractéristiques de chaque exemple + fréquence documentaire.
        listes_caracteristiques = []
        frequences = {}
        i = 0
        tantque i < n:
            caracts = soi._caracteristiques(textes[i])
            listes_caracteristiques.ajouter(caracts)
            pour c dans caracts:
                frequences[c] = frequences.obtenir(c, 0) + 1
            i += 1
        vocabulaire = []
        frequence_min = soi.options["frequence_min"]
        pour c dans frequences.cles():
            si frequences[c] >= frequence_min:
                vocabulaire.ajouter(c)
        vocabulaire.trier()
        soi.vocabulaire = vocabulaire
        soi.index = {}
        i = 0
        tantque i < longueur(vocabulaire):
            soi.index[vocabulaire[i]] = i
            i += 1
        taille_vocabulaire = longueur(vocabulaire)
        if taille_vocabulaire == 0:
            lever ErreurValeur("vocabulaire vide : aucun exemple exploitable")
        # Exemples convertis en listes d'indices de caractéristiques.
        ids_exemples = []
        cibles = []
        i = 0
        tantque i < n:
            ids = []
            pour c dans listes_caracteristiques[i]:
                si c dans soi.index:
                    ids.ajouter(soi.index[c])
            ids.trier()
            ids_exemples.ajouter(ids)
            cibles.ajouter(classe_vers_indice[etiquettes[i]])
            i += 1
        nb_classes = longueur(classes)
        poids = []
        biais = []
        c = 0
        tantque c < nb_classes:
            ligne = []
            j = 0
            tantque j < taille_vocabulaire:
                ligne.ajouter(0.0)
                j += 1
            poids.ajouter(ligne)
            biais.ajouter(0.0)
            c += 1
        iterations = soi.options["iterations"]
        taux = soi.options["taux"] * 1.0
        l2 = soi.options["l2"] * 1.0
        ordre = []
        i = 0
        tantque i < n:
            ordre.ajouter(i)
            i += 1
        pertes = []
        e = 0
        tantque e < iterations:
            ordre = _melanger(ordre, soi.options["graine"] + e * 7919)
            perte = 0.0
            pour position dans ordre:
                ids = ids_exemples[position]
                cible = cibles[position]
                scores = []
                c = 0
                tantque c < nb_classes:
                    s = biais[c]
                    ligne = poids[c]
                    pour f dans ids:
                        s += ligne[f]
                    scores.ajouter(s)
                    c += 1
                probabilites = _softmax(scores)
                proba_cible = probabilites[cible]
                si proba_cible < 1e-12:
                    proba_cible = 1e-12
                perte -= mathématiques.log(proba_cible)
                c = 0
                tantque c < nb_classes:
                    p = probabilites[c]
                    g = p - (1.0 si c == cible sinon 0.0)
                    biais[c] -= taux * g
                    ligne = poids[c]
                    pour f dans ids:
                        ligne[f] -= taux * (g + l2 * ligne[f])
                    c += 1
            pertes.ajouter(perte / (n * 1.0))
            e += 1
        soi.classes = classes
        soi.poids = poids
        soi.biais = biais
        soi.pertes = pertes
        soi.nb_exemples = n
        soi.entraine = Vrai
        retourner soi

    def _scores(soi, texte):
        si soi.entraine == Faux:
            lever ErreurValeur("le classifieur n'est pas entraîné")
        ids = []
        pour c dans soi._caracteristiques(texte):
            si c dans soi.index:
                ids.ajouter(soi.index[c])
        ids.trier()
        scores = []
        c = 0
        tantque c < longueur(soi.classes):
            s = soi.biais[c]
            ligne = soi.poids[c]
            pour f dans ids:
                s += ligne[f]
            scores.ajouter(s)
            c += 1
        retourner scores

    def probabilites(soi, texte):
        """Dictionnaire {classe: probabilité} pour un texte."""
        scores = soi._scores(texte)
        probs = _softmax(scores)
        resultat = {}
        i = 0
        tantque i < longueur(soi.classes):
            resultat[soi.classes[i]] = probs[i]
            i += 1
        retourner resultat

    def predire(soi, texte):
        """Prédit la classe d'un texte.

        Retourne {"classe": ..., "confiance": ..., "candidates": [...]}
        avec au plus trois candidats triés par probabilité décroissante.
        """
        probs = soi.probabilites(texte)
        candidats = []
        pour nom_classe dans soi.classes:
            _inserer_candidat(candidats, {"classe": nom_classe, "probabilite": probs[nom_classe]})
        si longueur(candidats) > 3:
            candidats = candidats[:3]
        meilleur = candidats[0]
        retourner {
            "classe": meilleur["classe"],
            "confiance": meilleur["probabilite"],
            "candidates": candidats
        }

    def evaluation(soi, textes, etiquettes):
        """Évalue le modèle sur un jeu étiqueté (exactitude, matrice, erreurs)."""
        si longueur(textes) != longueur(etiquettes):
            lever ErreurValeur("textes et etiquettes doivent avoir la même longueur")
        total = longueur(textes)
        correctes = 0
        matrice = {}
        pour c dans soi.classes:
            ligne = {}
            pour c2 dans soi.classes:
                ligne[c2] = 0
            matrice[c] = ligne
        erreurs = []
        i = 0
        tantque i < total:
            attendu = etiquettes[i]
            resultat = soi.predire(textes[i])
            obtenu = resultat["classe"]
            si matrice.obtenir(attendu, Rien) == Rien:
                ligne = {}
                ligne[obtenu] = 0
                matrice[attendu] = ligne
            matrice[attendu][obtenu] = matrice[attendu].obtenir(obtenu, 0) + 1
            si obtenu == attendu:
                correctes += 1
            sinon:
                erreurs.ajouter({
                    "texte": textes[i],
                    "attendu": attendu,
                    "obtenu": obtenu,
                    "confiance": resultat["confiance"]
                })
            i += 1
        exactitude = 0.0
        si total > 0:
            exactitude = correctes / (total * 1.0)
        retourner {
            "total": total,
            "correctes": correctes,
            "exactitude": exactitude,
            "matrice": matrice,
            "erreurs": erreurs
        }

    def vers_dict(soi):
        """Sérialise le modèle en dictionnaire compatible JSON."""
        si soi.entraine == Faux:
            lever ErreurValeur("le classifieur n'est pas entraîné")
        poids = []
        pour ligne dans soi.poids:
            copie = []
            pour w dans ligne:
                copie.ajouter(arrondir(w, 4))
            poids.ajouter(copie)
        biais = []
        pour b dans soi.biais:
            biais.ajouter(arrondir(b, 4))
        options = {}
        pour cle dans soi.options.cles():
            options[cle] = soi.options[cle]
        perte_finale = 0.0
        si longueur(soi.pertes) > 0:
            perte_finale = arrondir(soi.pertes[longueur(soi.pertes) - 1], 6)
        retourner {
            "format": FORMAT_MODELE,
            "version": VERSION_FORMAT,
            "options": options,
            "classes": soi.classes.copier(),
            "vocabulaire": soi.vocabulaire.copier(),
            "poids": poids,
            "biais": biais,
            "nb_exemples": soi.nb_exemples,
            "perte_finale": perte_finale
        }


def _inserer_candidat(candidats, candidat):
    """Insertion triée : probabilité décroissante, puis classe croissante."""
    position = longueur(candidats)
    i = 0
    tantque i < longueur(candidats):
        actuel = candidats[i]
        si candidat["probabilite"] > actuel["probabilite"]:
            position = i
            casser
        si candidat["probabilite"] == actuel["probabilite"] et candidat["classe"] < actuel["classe"]:
            position = i
            casser
        i += 1
    candidats.inserer(position, candidat)


def entrainer(textes, etiquettes, options=Rien):
    """Raccourci : crée un ClassifieurTexte, l'entraîne et le retourne."""
    modele = ClassifieurTexte(options)
    modele.entrainer(textes, etiquettes)
    retourner modele


def charger(donnees):
    """Reconstruit un ClassifieurTexte depuis un dictionnaire (JSON chargé)."""
    si type(donnees) != type({}):
        lever ErreurValeur("modèle invalide : un dictionnaire est attendu")
    si donnees.obtenir("format", "") != FORMAT_MODELE:
        lever ErreurValeur("modèle invalide : format inconnu")
    si donnees.obtenir("version", 0) != VERSION_FORMAT:
        lever ErreurValeur("modèle invalide : version non prise en charge")
    classes = donnees.obtenir("classes", Rien)
    vocabulaire = donnees.obtenir("vocabulaire", Rien)
    poids = donnees.obtenir("poids", Rien)
    biais = donnees.obtenir("biais", Rien)
    si type(classes) != type([]) ou longueur(classes) < 2:
        lever ErreurValeur("modèle invalide : classes manquantes")
    si type(vocabulaire) != type([]) ou longueur(vocabulaire) == 0:
        lever ErreurValeur("modèle invalide : vocabulaire manquant")
    si type(poids) != type([]) ou longueur(poids) != longueur(classes):
        lever ErreurValeur("modèle invalide : poids incohérents")
    si type(biais) != type([]) ou longueur(biais) != longueur(classes):
        lever ErreurValeur("modèle invalide : biais incohérents")
    taille = longueur(vocabulaire)
    pour ligne dans poids:
        si type(ligne) != type([]) ou longueur(ligne) != taille:
            lever ErreurValeur("modèle invalide : ligne de poids incohérente")
    modele = ClassifieurTexte(donnees.obtenir("options", Rien))
    modele.classes = classes.copier()
    modele.vocabulaire = vocabulaire.copier()
    modele.index = {}
    i = 0
    tantque i < taille:
        modele.index[vocabulaire[i]] = i
        i += 1
    modele.poids = []
    pour ligne dans poids:
        copie = []
        pour w dans ligne:
            copie.ajouter(w * 1.0)
        modele.poids.ajouter(copie)
    modele.biais = []
    pour b dans biais:
        modele.biais.ajouter(b * 1.0)
    modele.nb_exemples = donnees.obtenir("nb_exemples", 0)
    modele.pertes = []
    si donnees.obtenir("perte_finale", Rien) != Rien:
        modele.pertes.ajouter(donnees["perte_finale"] * 1.0)
    modele.entraine = Vrai
    retourner modele
