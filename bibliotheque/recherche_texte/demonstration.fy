"""Démonstration du paquet recherche_texte."""
importer recherche_texte

afficher("=== recherche_texte ===")
documents = [
    "Le chat dort sur le canapé du salon.",
    "Le chien aboie dans le jardin.",
    "Le paquet geometrie calcule les aires et les volumes."
]
tfidf = recherche_texte.IndexTFIDF(documents)
afficher("Taille de l'index :", tfidf.taille())
afficher("Vocabulaire :", tfidf.vocabulaire())
afficher("Vecteur de la requête :", tfidf.vecteur("aire d'un cercle"))
afficher("Recherche « où dort le chat ? » :", tfidf.rechercher("où dort le chat ?", 2))
afficher("Similarité « chat » / « chien » :", tfidf.similarite("chat", "chien"))

bm25 = recherche_texte.BM25(documents)
afficher("BM25 « paquet geometrie aire » :", bm25.rechercher("paquet geometrie aire", 2))
