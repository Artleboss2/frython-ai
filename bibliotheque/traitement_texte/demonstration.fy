"""Démonstration du paquet traitement_texte."""
importer traitement_texte

afficher("=== traitement_texte ===")
texte = "Les paquets Frython sont géniaux, non ?"
afficher("Texte :", texte)
afficher("Sans accents :", traitement_texte.sans_accents("Été à Noël, œuvre"))
afficher("Normalisé :", traitement_texte.normaliser(texte))
afficher("Mots :", traitement_texte.mots(texte))
afficher("Sans mots vides :", traitement_texte.sans_mots_vides(traitement_texte.mots(texte)))
afficher("Racines :", traitement_texte.racine("installations"), traitement_texte.racine("réponses"), traitement_texte.racine("paquets"))
afficher("Mots-clés :", traitement_texte.mots_cles(texte))
afficher("Bigrammes :", traitement_texte.ngrammes(traitement_texte.mots("comment installer un paquet"), 2))
afficher("Caractéristiques :", traitement_texte.caracteristiques("Comment installer un paquet ?"))
afficher("Sans bigrammes :", traitement_texte.caracteristiques("Comment installer un paquet ?", {"bigrammes": Faux}))
