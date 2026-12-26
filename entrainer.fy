"""Entraîne le classifieur d'intentions de Frya (local, sans GPU).

À lancer depuis la racine du dépôt frython-ai :
    frython entrainer.fy

Le script :
  1. lit donnees/intentions.json ;
  2. mesure l'exactitude sur une validation interne (15 % tenus à part) ;
  3. entraîne le modèle final sur 100 % des exemples ;
  4. écrit modele/intentions.json et modele/rapport_entrainement.json.

Aucun accès réseau, aucun GPU : la régression logistique du paquet
classification_texte tient dans quelques mégaoctets de RAM.
"""

importer fichiers, temps, systeme
importer donnees_json, classification_texte

CHEMIN_INTENTIONS = "donnees/intentions.json"
CHEMIN_CONNAISSANCES = "donnees/connaissances.json"
CHEMIN_MODELE = "modele/intentions.json"
CHEMIN_RAPPORT = "modele/rapport_entrainement.json"
VERSION_FRYA = "1.0.0"

OPTIONS = {
    "iterations": 80,
    "taux": 0.5,
    "l2": 0.0001,
    "graine": 42,
    "frequence_min": 1,
    "radicaux": Vrai,
    "bigrammes": Vrai,
    "sans_mots_vides": Faux
}
PROPORTION_VALIDATION = 0.15
GRAINE_VALIDATION = 2026


def echouer(message):
    afficher("Erreur :", message)
    afficher("Lancez ce script depuis la racine du dépôt frython-ai.")
    systeme.sortie(1)


si fichiers.existe(CHEMIN_INTENTIONS) == Faux:
    echouer("fichier introuvable : " + CHEMIN_INTENTIONS)

debut = temps.chrono()
afficher("=== Entraînement de Frya ===")

donnees = donnees_json.analyser(fichiers.lire_texte(CHEMIN_INTENTIONS))
intentions = donnees.obtenir("intentions", Rien)
si intentions == Rien:
    echouer("clé « intentions » absente de " + CHEMIN_INTENTIONS)

cles = intentions.cles()
cles.trier()
textes = []
etiquettes = []
compteurs = {}
pour intention dans cles:
    phrases = intentions[intention]
    compteurs[intention] = longueur(phrases)
    pour phrase dans phrases:
        textes.ajouter(phrase)
        etiquettes.ajouter(intention)

total = longueur(textes)
si total < 10:
    echouer("jeu d'entraînement trop petit")
afficher("Intentions :", longueur(cles), "| exemples :", total)

# 1. Validation interne : le modèle de contrôle ne voit jamais les 15 % de test.
decoupe = classification_texte.diviser_donnees(textes, etiquettes, PROPORTION_VALIDATION, GRAINE_VALIDATION)
modele_validation = classification_texte.entrainer(
    decoupe["entrainement"]["textes"],
    decoupe["entrainement"]["etiquettes"],
    OPTIONS
)
evaluation = modele_validation.evaluation(decoupe["test"]["textes"], decoupe["test"]["etiquettes"])
exactitude = arrondir(evaluation["exactitude"] * 100.0, 1)
afficher("Validation interne :", evaluation["correctes"], "/", evaluation["total"], "soit", exactitude, "%")
pour erreur dans evaluation["erreurs"]:
    afficher("  - attente", erreur["attendu"], "| obtenu", erreur["obtenu"], "|", erreur["texte"])

# 2. Modèle final entraîné sur tous les exemples.
modele = classification_texte.entrainer(textes, etiquettes, OPTIONS)
donnees_modele = modele.vers_dict()
si fichiers.existe("modele") == Faux:
    fichiers.creer_dossier("modele")
fichiers.ecrire_texte(CHEMIN_MODELE, donnees_json.vers_texte(donnees_modele) + "\n")

perte_initiale = modele.pertes[0]
perte_finale = modele.pertes[longueur(modele.pertes) - 1]
duree = temps.chrono() - debut

# 3. Rapport lisible et vérifiable.
rapport = {
    "frya_version": VERSION_FRYA,
    "donnees": {
        "fichier": CHEMIN_INTENTIONS,
        "exemples": total,
        "intentions": compteurs
    },
    "options": OPTIONS,
    "validation_interne": {
        "proportion_test": PROPORTION_VALIDATION,
        "graine": GRAINE_VALIDATION,
        "total": evaluation["total"],
        "correctes": evaluation["correctes"],
        "exactitude": arrondir(evaluation["exactitude"], 4),
        "erreurs": evaluation["erreurs"]
    },
    "entrainement_final": {
        "exemples": modele.nb_exemples,
        "vocabulaire": longueur(modele.vocabulaire),
        "classes": modele.classes,
        "perte_initiale": arrondir(perte_initiale, 4),
        "perte_finale": arrondir(perte_finale, 4)
    },
    "duree_secondes": arrondir(duree, 2)
}
fichiers.ecrire_texte(CHEMIN_RAPPORT, donnees_json.formater(rapport, 2) + "\n")

si fichiers.existe(CHEMIN_CONNAISSANCES) == Vrai:
    base = donnees_json.analyser(fichiers.lire_texte(CHEMIN_CONNAISSANCES))
    afficher("Base vérifiée :", longueur(base.obtenir("sujets", [])), "sujets |", longueur(base.obtenir("paquets", {})), "paquets")
afficher("Modèle final :", total, "exemples | vocabulaire", longueur(modele.vocabulaire), "| perte", arrondir(perte_initiale, 3), "->", arrondir(perte_finale, 4))
afficher("Durée totale :", arrondir(duree, 2), "s")
afficher("Modèle écrit :", CHEMIN_MODELE)
afficher("Rapport écrit :", CHEMIN_RAPPORT)
