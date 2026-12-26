"""Démonstration du paquet donnees_json."""
importer donnees_json

afficher("=== donnees_json ===")
texte = '{"nom": "Frya", "version": 1, "paquets": ["geometrie", "dates"], "actif": true, "note": null}'
donnees = donnees_json.analyser(texte)
afficher("Nom :", donnees["nom"])
afficher("Paquets :", donnees["paquets"])
afficher("Valide :", donnees_json.valider(texte))
afficher("Compact :", donnees_json.vers_texte(donnees))
afficher("Formaté :")
afficher(donnees_json.formater(donnees, 2))
afficher("JSON invalide refusé :", donnees_json.valider('{"a": 1,}') == Faux)
