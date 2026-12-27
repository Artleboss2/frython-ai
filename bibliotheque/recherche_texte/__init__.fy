"""Paquet recherche_texte : recherche par mots-clés en Frython pur.

Deux modèles classiques, inspirés de scikit-learn (TfidfVectorizer) et de
rank_bm25 :
  - IndexTFIDF : pondération TF-IDF (fréquence sous-linéaire) + similarité
    cosinus ; idéal pour retrouver le sujet d'une question courte.
  - BM25 : pondération Okapi BM25 (k1, b) ; adaptée aux requêtes plus longues.

Les deux découpent les textes avec traitement_texte.mots_cles (racines des
mots, sans mots vides). Aucun module externe, aucun accès fichier ni réseau.

Utilisation :
    importer recherche_texte
    index = recherche_texte.IndexTFIDF(["le chat dort", "le chien aboie"])
    afficher(index.rechercher("où dort le chat ?"))
"""

importer traitement_texte, mathématiques

LN2 = 0.6931471805599453


def _ln(valeur):
    si valeur <= 0.0:
        retourner 0.0
    retourner mathématiques.log(valeur)


def _poids_tf(frequence, sous_lineaire):
    si frequence <= 0:
        retourner 0.0
    si sous_lineaire == Vrai:
        retourner 1.0 + _ln(frequence * 1.0)
    retourner frequence * 1.0


def similarite_cosinus(vecteur_a, vecteur_b):
    """Similarité cosinus entre deux dictionnaires {terme: poids}."""
    produit = 0.0
    si longueur(vecteur_a) > longueur(vecteur_b):
        pour t dans vecteur_b.cles():
            si t dans vecteur_a:
                produit += vecteur_a[t] * vecteur_b[t]
    sinon:
        pour t dans vecteur_a.cles():
            si t dans vecteur_b:
                produit += vecteur_a[t] * vecteur_b[t]
    norme_a = 0.0
    pour t dans vecteur_a.cles():
        norme_a += vecteur_a[t] * vecteur_a[t]
    norme_b = 0.0
    pour t dans vecteur_b.cles():
        norme_b += vecteur_b[t] * vecteur_b[t]
    si norme_a <= 0.0 ou norme_b <= 0.0:
        retourner 0.0
    retourner produit / ((norme_a ** 0.5) * (norme_b ** 0.5))


def _inserer_resultat(resultats, resultat):
    """Insertion triée : score décroissant, puis indice croissant."""
    position = longueur(resultats)
    i = 0
    tantque i < longueur(resultats):
        actuel = resultats[i]
        si resultat["score"] > actuel["score"]:
            position = i
            casser
        si resultat["score"] == actuel["score"] et resultat["indice"] < actuel["indice"]:
            position = i
            casser
        i += 1
    resultats.inserer(position, resultat)


class IndexTFIDF:
    """Index TF-IDF avec recherche par similarité cosinus."""

    def __init__(soi, documents=Rien, options=Rien):
        soi.options = {"sous_lineaire": Vrai, "lissage": 1.0, "normaliser": Vrai}
        si options != Rien:
            pour cle dans options.cles():
                soi.options[cle] = options[cle]
        soi.documents = []
        soi.termes_documents = []
        soi.idf = {}
        soi.vecteurs = []
        soi.nb_documents = 0
        si documents != Rien:
            soi.entrainer(documents)

    def _decouper(soi, texte):
        retourner traitement_texte.mots_cles(texte)

    def entrainer(soi, documents):
        """Indexe une liste de textes (chaque texte = un document)."""
        soi.documents = []
        pour d dans documents:
            soi.documents.ajouter(d)
        soi.nb_documents = longueur(soi.documents)
        soi.termes_documents = []
        frequences_df = {}
        pour d dans soi.documents:
            termes = soi._decouper(d)
            soi.termes_documents.ajouter(termes)
            vus = {}
            pour t dans termes:
                si (t dans vus) == Faux:
                    vus[t] = Vrai
                    frequences_df[t] = frequences_df.obtenir(t, 0) + 1
        soi.idf = {}
        lissage = soi.options["lissage"] * 1.0
        pour t dans frequences_df.cles():
            df = frequences_df[t]
            soi.idf[t] = _ln((1.0 + soi.nb_documents) / (lissage + df)) + 1.0
        soi.vecteurs = []
        i = 0
        tantque i < soi.nb_documents:
            soi.vecteurs.ajouter(soi.vecteur(soi.documents[i], soi.termes_documents[i]))
            i += 1
        retourner soi

    def vecteur(soi, texte, termes=Rien):
        """Vecteur TF-IDF normalisé (dictionnaire {terme: poids}) d'un texte."""
        si termes == Rien:
            termes = soi._decouper(texte)
        frequences = {}
        pour t dans termes:
            si t dans soi.idf:
                frequences[t] = frequences.obtenir(t, 0) + 1
        vecteur = {}
        pour t dans frequences.cles():
            poids = _poids_tf(frequences[t], soi.options["sous_lineaire"]) * soi.idf[t]
            vecteur[t] = poids
        si soi.options["normaliser"] == Vrai:
            norme = 0.0
            pour t dans vecteur.cles():
                norme += vecteur[t] * vecteur[t]
            norme = norme ** 0.5
            si norme > 0.0:
                pour t dans vecteur.cles():
                    vecteur[t] = vecteur[t] / norme
        retourner vecteur

    def similarite(soi, texte_a, texte_b):
        """Similarité cosinus entre deux textes."""
        retourner similarite_cosinus(soi.vecteur(texte_a), soi.vecteur(texte_b))

    def rechercher(soi, requete, nombre=5):
        """Retourne les meilleurs documents : liste de {indice, score, document}."""
        requete_vecteur = soi.vecteur(requete)
        resultats = []
        si longueur(requete_vecteur) == 0:
            retourner resultats
        i = 0
        tantque i < soi.nb_documents:
            score = similarite_cosinus(requete_vecteur, soi.vecteurs[i])
            si score > 0.0:
                _inserer_resultat(resultats, {
                    "indice": i,
                    "score": score,
                    "document": soi.documents[i]
                })
            i += 1
        si nombre < 0:
            nombre = 0
        si longueur(resultats) > nombre:
            retourner resultats[:nombre]
        retourner resultats

    def rechercher_pondere(soi, ponderes, nombre=5):
        """Recherche avec des poids de requête explicites {terme: poids}.

        Chaque terme est multiplié par son IDF puis le vecteur est normalisé.
        Sert à étendre une requête (thésaurus) sans modifier l'index.
        """
        vecteur = {}
        pour t dans ponderes.cles():
            si t dans soi.idf:
                poids = ponderes[t] * soi.idf[t]
                si poids > 0.0:
                    vecteur[t] = poids
        si longueur(vecteur) == 0:
            retourner []
        norme = 0.0
        pour t dans vecteur.cles():
            norme += vecteur[t] * vecteur[t]
        norme = norme ** 0.5
        si norme > 0.0:
            pour t dans vecteur.cles():
                vecteur[t] = vecteur[t] / norme
        resultats = []
        i = 0
        tantque i < soi.nb_documents:
            score = similarite_cosinus(vecteur, soi.vecteurs[i])
            si score > 0.0:
                _inserer_resultat(resultats, {
                    "indice": i,
                    "score": score,
                    "document": soi.documents[i]
                })
            i += 1
        si nombre < 0:
            nombre = 0
        si longueur(resultats) > nombre:
            retourner resultats[:nombre]
        retourner resultats

    def taille(soi):
        """Nombre de documents indexés."""
        retourner soi.nb_documents

    def vocabulaire(soi):
        """Liste triée des termes indexés."""
        termes = soi.idf.cles()
        termes.trier()
        retourner termes

    def document(soi, indice):
        """Texte d'origine du document d'indice donné."""
        si indice < 0 ou indice >= soi.nb_documents:
            lever ErreurIndex("indice de document hors limites : " + chaine(indice))
        retourner soi.documents[indice]


class BM25:
    """Classement Okapi BM25 (paramètres k1 et b)."""

    def __init__(soi, documents=Rien, k1=1.5, b=0.75):
        soi.k1 = k1 * 1.0
        soi.b = b * 1.0
        soi.documents = []
        soi.termes_documents = []
        soi.frequences = []
        soi.longueurs = []
        soi.idf = {}
        soi.nb_documents = 0
        soi.longueur_moyenne = 1.0
        si documents != Rien:
            soi.entrainer(documents)

    def _decouper(soi, texte):
        retourner traitement_texte.mots_cles(texte)

    def entrainer(soi, documents):
        """Indexe une liste de textes pour BM25."""
        soi.documents = []
        pour d dans documents:
            soi.documents.ajouter(d)
        soi.nb_documents = longueur(soi.documents)
        soi.termes_documents = []
        soi.frequences = []
        soi.longueurs = []
        frequences_df = {}
        total_longueur = 0
        pour d dans soi.documents:
            termes = soi._decouper(d)
            soi.termes_documents.ajouter(termes)
            compte = {}
            pour t dans termes:
                compte[t] = compte.obtenir(t, 0) + 1
            soi.frequences.ajouter(compte)
            longueur_doc = longueur(termes)
            soi.longueurs.ajouter(longueur_doc)
            total_longueur += longueur_doc
            pour t dans compte.cles():
                frequences_df[t] = frequences_df.obtenir(t, 0) + 1
        si soi.nb_documents > 0:
            soi.longueur_moyenne = total_longueur / (soi.nb_documents * 1.0)
        sinon:
            soi.longueur_moyenne = 1.0
        si soi.longueur_moyenne <= 0.0:
            soi.longueur_moyenne = 1.0
        soi.idf = {}
        pour t dans frequences_df.cles():
            df = frequences_df[t]
            soi.idf[t] = _ln(1.0 + (soi.nb_documents - df + 0.5) / (df + 0.5))
        retourner soi

    def score_document(soi, indice, termes_requete):
        """Score BM25 du document d'indice donné pour les termes fournis."""
        requete = {}
        pour t dans termes_requete:
            requete[t] = requete.obtenir(t, 0) + 1
        doc = soi.frequences[indice]
        dl = soi.longueurs[indice] * 1.0
        score = 0.0
        pour t dans requete.cles():
            si t dans soi.idf:
                tf = doc.obtenir(t, 0) * 1.0
                si tf > 0.0:
                    denominateur = tf + soi.k1 * (1.0 - soi.b + soi.b * dl / soi.longueur_moyenne)
                    score += soi.idf[t] * (tf * (soi.k1 + 1.0)) / denominateur * requete[t]
        retourner score

    def rechercher(soi, requete, nombre=5):
        """Retourne les meilleurs documents : liste de {indice, score, document}."""
        termes = soi._decouper(requete)
        resultats = []
        si longueur(termes) == 0:
            retourner resultats
        i = 0
        tantque i < soi.nb_documents:
            score = soi.score_document(i, termes)
            si score > 0.0:
                _inserer_resultat(resultats, {
                    "indice": i,
                    "score": score,
                    "document": soi.documents[i]
                })
            i += 1
        si nombre < 0:
            nombre = 0
        si longueur(resultats) > nombre:
            retourner resultats[:nombre]
        retourner resultats

    def taille(soi):
        """Nombre de documents indexés."""
        retourner soi.nb_documents

    def document(soi, indice):
        """Texte d'origine du document d'indice donné."""
        si indice < 0 ou indice >= soi.nb_documents:
            lever ErreurIndex("indice de document hors limites : " + chaine(indice))
        retourner soi.documents[indice]
