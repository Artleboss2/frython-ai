"""Démonstration du paquet frya : une petite conversation complète.

À lancer depuis la racine du dépôt frython-ai :
    frython bibliotheque/frya/demonstration.fy
"""
importer fichiers
importer donnees_json, frya

connaissances = donnees_json.analyser(fichiers.lire_texte("donnees/connaissances.json"))
reponses = donnees_json.analyser(fichiers.lire_texte("donnees/reponses.json"))
modele = donnees_json.analyser(fichiers.lire_texte("modele/intentions.json"))

assistant = frya.Assistant(connaissances, modele, reponses)

afficher("=== frya " + frya.VERSION + " ===")
messages = [
    "Bonjour Frya !",
    "Qui es-tu ?",
    "Comment installer un paquet ?",
    "geometrie",
    "Et un exemple ?",
    "Et comment le désinstaller ?",
    "Quelle est la version de Frython ?",
    "Et qui a créé Frython ?",
    "As-tu de la mémoire ?",
    "Quelle est la capitale de la France ?",
    "Merci beaucoup !",
    "Au revoir"
]

pour message dans messages:
    resultat = assistant.repondre(message)
    afficher("")
    afficher("Vous : " + message)
    lignes = resultat["reponse"].diviser("\n")
    afficher("Frya : " + lignes[0])
    si longueur(lignes) > 1:
        afficher("       (" + chaine(longueur(lignes)) + " lignes de réponse)")
    entite = resultat["entite"]
    si entite == Rien:
        entite = "aucune"
    afficher("       [intention=" + resultat["intention"] + ", source=" + resultat["source"] + ", entite=" + entite + ", abstention=" + chaine(resultat["abstention"]) + "]")
