"""Démonstration du paquet classification_texte."""
importer classification_texte

afficher("=== classification_texte ===")
textes = [
    "bonjour", "salut", "bonsoir", "coucou", "hello",
    "merci", "merci beaucoup", "merci bien", "je vous remercie",
    "au revoir", "à bientôt", "bye", "salut à toi",
    "comment installer un paquet", "où trouver la documentation", "combien de paquets"
]
etiquettes = [
    "salutation", "salutation", "salutation", "salutation", "salutation",
    "remerciement", "remerciement", "remerciement", "remerciement",
    "au_revoir", "au_revoir", "au_revoir", "salutation",
    "question", "question", "question"
]
modele = classification_texte.entrainer(textes, etiquettes, {"iterations": 60})
afficher("Classes :", modele.classes)
afficher("Perte initiale -> finale :", modele.pertes[0], "->", modele.pertes[longueur(modele.pertes) - 1])
afficher("Prédiction de « salut » :", modele.predire("salut"))
afficher("Prédiction de « merci infiniment » :", modele.predire("merci infiniment"))
afficher("Prédiction de « comment créer un paquet ? » :", modele.predire("comment créer un paquet ?"))
evaluation = modele.evaluation(textes, etiquettes)
afficher("Exactitude (entraînement) :", evaluation["exactitude"], "sur", evaluation["total"], "exemples")
donnees = modele.vers_dict()
copie = classification_texte.charger(donnees)
afficher("Copie rechargée, prédiction identique :", copie.predire("salut")["classe"] == modele.predire("salut")["classe"])
decoupe = classification_texte.diviser_donnees(textes, etiquettes, 0.25, 42)
afficher("Découpe :", longueur(decoupe["entrainement"]["textes"]), "entraînement,", longueur(decoupe["test"]["textes"]), "test")
