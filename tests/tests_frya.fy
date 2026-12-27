"""Tests automatiques des paquets de frython-ai et de Frya.

À lancer depuis la racine du dépôt :
    frython tests/tests_frya.fy

Sort avec le code 0 si tous les tests passent, 1 sinon.
"""
importer fichiers, systeme
importer donnees_json, traitement_texte, recherche_texte, classification_texte, frya

resultats = []


def verifier(nom, condition):
    ok = condition == Vrai
    resultats.ajouter({"nom": nom, "ok": ok})
    si ok == Vrai:
        afficher("  ok    " + nom)
    sinon:
        afficher("  ECHEC " + nom)


def contient(texte, extrait):
    retourner texte.trouver(extrait) >= 0


afficher("=== 1. donnees_json ===")
donnees = donnees_json.analyser("{\"nom\": \"Frya\", \"scores\": [12, 15.5, true, null]}")
verifier("analyser : chaîne", donnees["nom"] == "Frya")
verifier("analyser : liste et nombres", donnees["scores"][0] == 12 et donnees["scores"][2] == Vrai et donnees["scores"][3] == Rien)
texte_compact = donnees_json.vers_texte(donnees)
verifier("vers_texte puis analyser", donnees_json.analyser(texte_compact)["nom"] == "Frya")
verifier("formater puis analyser", donnees_json.analyser(donnees_json.formater(donnees, 2))["scores"][1] == 15.5)
verifier("valider : JSON invalide refuse", donnees_json.valider("{\"a\": 1,}") == Faux)

afficher("=== 2. traitement_texte ===")
verifier("sans_accents", traitement_texte.sans_accents("Été à Noël") == "ete a Noel")
verifier("normaliser", traitement_texte.normaliser("  Les paquets Frython ! ") == "les paquets frython")
verifier("racine installer/installation", traitement_texte.racine("installer") == traitement_texte.racine("installation"))
verifier("racine comment intact", traitement_texte.racine("comment") == "comment")
verifier("racine fonctionnement", traitement_texte.racine("fonctionnement") == "fonctionn")
verifier("mots_cles paquets", "paquet" dans traitement_texte.mots_cles("Les paquets Frython"))
verifier("ngrammes", longueur(traitement_texte.ngrammes(traitement_texte.mots("comment installer un paquet"), 2)) == 3)

afficher("=== 3. recherche_texte ===")
documents = [
    "Le chat dort sur le canapé du salon.",
    "Le chien aboie dans le jardin.",
    "Le paquet geometrie calcule les aires et les volumes."
]
index = recherche_texte.IndexTFIDF(documents)
trouves = index.rechercher("calculer une aire avec geometrie", 2)
verifier("TF-IDF retrouve le bon document", longueur(trouves) > 0 et trouves[0]["indice"] == 2)
verifier("TF-IDF score borné", longueur(trouves) > 0 et trouves[0]["score"] > 0.0 et trouves[0]["score"] <= 1.0)
verifier("TF-IDF taille", index.taille() == 3)
bm25 = recherche_texte.BM25(documents)
trouves_bm25 = bm25.rechercher("geometrie aire", 1)
verifier("BM25 retrouve le bon document", longueur(trouves_bm25) > 0 et trouves_bm25[0]["indice"] == 2)
pondere = index.rechercher_pondere({"geometri": 1.0, "air": 0.5}, 1)
verifier("TF-IDF pondéré retrouve le bon document", longueur(pondere) > 0 et pondere[0]["indice"] == 2)
verifier("TF-IDF pondéré vide", longueur(index.rechercher_pondere({}, 2)) == 0)

afficher("=== 4. classification_texte ===")
textes = ["bonjour", "salut", "bonsoir", "merci", "merci beaucoup", "au revoir", "à bientôt"]
etiquettes = ["salutation", "salutation", "salutation", "remerciement", "remerciement", "au_revoir", "au_revoir"]
petit = classification_texte.entrainer(textes, etiquettes, {"iterations": 60})
verifier("predire salut", petit.predire("salut")["classe"] == "salutation")
verifier("predire merci", petit.predire("merci beaucoup")["classe"] == "remerciement")
verifier("predire au revoir", petit.predire("à bientôt")["classe"] == "au_revoir")
copie = classification_texte.charger(petit.vers_dict())
verifier("modele recharge identique", copie.predire("salut")["classe"] == petit.predire("salut")["classe"])
decoupe = classification_texte.diviser_donnees(textes, etiquettes, 0.3, 42)
verifier("diviser_donnees conserve le total", longueur(decoupe["entrainement"]["textes"]) + longueur(decoupe["test"]["textes"]) == longueur(textes))

afficher("=== 5. frya ===")
si fichiers.existe("modele/intentions.json") == Faux:
    afficher("ECHEC : modele/intentions.json introuvable (lancez ce script depuis la racine du dépôt).")
    systeme.sortie(1)

connaissances = donnees_json.analyser(fichiers.lire_texte("donnees/connaissances.json"))
reponses = donnees_json.analyser(fichiers.lire_texte("donnees/reponses.json"))
modele = donnees_json.analyser(fichiers.lire_texte("modele/intentions.json"))
assistant = frya.Assistant(connaissances, modele, reponses)

assistant.reinitialiser()
r = assistant.repondre("Bonjour Frya !")
verifier("salutation", r["intention"] == "salutation" et r["abstention"] == Faux)

assistant.reinitialiser()
r = assistant.repondre("Comment installer un paquet ?")
verifier("attente : demande le paquet", r["source"] == "frython_paquet_installer" et r["entite"] == Rien et contient(r["reponse"], "Quel paquet voulez-vous installer"))
r = assistant.repondre("geometrie")
verifier("attente : paquet fourni", r["source"] == "frython_paquet_installer" et r["entite"] == "geometrie" et contient(r["reponse"], "frython --install geometrie"))
r = assistant.repondre("Et un exemple ?")
verifier("contexte : exemple du paquet", r["source"] == "paquet:geometrie" et contient(r["reponse"], "geometrie.aire_cercle(3)"))
r = assistant.repondre("Et comment le désinstaller ?")
verifier("contexte : désinstallation", r["source"] == "frython_paquet_retirer" et r["entite"] == "geometrie" et contient(r["reponse"], "frython --retirer-paquet geometrie"))

assistant.reinitialiser()
r = assistant.repondre("Parle-moi du paquet pytorch")
verifier("entité directe : fiche pytorch", r["source"] == "paquet:pytorch" et r["entite"] == "pytorch")
r = assistant.repondre("Comment l'installer ?")
verifier("relance : installer pytorch", r["source"] == "frython_paquet_installer" et contient(r["reponse"], "frython --install pytorch"))
r = assistant.repondre("Qui t'a créée ?")
verifier("question directe : création de Frya", r["source"] == "frya_creation")

assistant.reinitialiser()
r = assistant.repondre("Quelle est la version de Frython ?")
verifier("version de Frython", r["source"] == "frython_version" et contient(r["reponse"], "3.5.1"))
r = assistant.repondre("Et qui a créé Frython ?")
verifier("relance : auteur de Frython", r["source"] == "frython_auteur" et contient(r["reponse"], "Arthur Godart"))

assistant.reinitialiser()
r = assistant.repondre("As-tu de la mémoire ?")
verifier("mémoire de conversation", r["source"] == "frya_memoire" et r["abstention"] == Faux)

assistant.reinitialiser()
r = assistant.repondre("Quelle est la capitale de la France ?")
verifier("hors domaine : abstention", r["abstention"] == Vrai)

assistant.reinitialiser()
r = assistant.repondre("Tu peux me donner la recette de la crêpe ?")
verifier("hors domaine cuisine : abstention", r["abstention"] == Vrai)

assistant.reinitialiser()
r = assistant.repondre("Comment installer Firefox ?")
verifier("hors domaine proche : Firefox", r["abstention"] == Vrai)

assistant.reinitialiser()
r = assistant.repondre("Quelle est la version de Windows ?")
verifier("hors domaine proche : Windows", r["abstention"] == Vrai)

assistant.reinitialiser()
r = assistant.repondre("Combien de paquets dans le dépôt npm ?")
verifier("hors domaine proche : npm", r["abstention"] == Vrai)

assistant.reinitialiser()
r = assistant.repondre("a")
verifier("message minuscule : abstention", r["abstention"] == Vrai et r["termine"] == Faux)

assistant.reinitialiser()
r = assistant.repondre("Tu peux me parler de politique ?")
verifier("hors domaine politique : abstention", r["abstention"] == Vrai)

assistant.reinitialiser()
r = assistant.repondre("Parle-moi du paquet pytorch")
r = assistant.repondre("Comment installer Word sur mon PC ?")
verifier("hors domaine en contexte : abstention", r["abstention"] == Vrai)
r = assistant.repondre("Comment le désinstaller ?")
verifier("contexte conservé après refus", r["source"] == "frython_paquet_retirer" et r["entite"] == "pytorch")

assistant.reinitialiser()
r = assistant.repondre("Parle-moi du paquet pytorch")
r = assistant.repondre("Quel temps fait-il à Paris ?")
verifier("hors domaine en contexte : météo", r["abstention"] == Vrai)
r = assistant.repondre("Et sa version ?")
verifier("relance hors sujet après refus : abstention", r["abstention"] == Vrai)
r = assistant.repondre("Comment le désinstaller ?")
verifier("paquet toujours utilisable après refus", r["source"] == "frython_paquet_retirer" et r["entite"] == "pytorch")

assistant.reinitialiser()
r = assistant.repondre("Au revoir")
verifier("au revoir : termine", r["intention"] == "au_revoir" et r["termine"] == Vrai)

assistant.reinitialiser()
r = assistant.repondre("Comment ajouter des connaissances à Frya ?")
verifier("ajout de connaissances", r["source"] == "frya_ajouter_savoir")

assistant.reinitialiser()
r = assistant.repondre("Comment se déroule l'entraînement du modèle ?")
verifier("domaine : entraînement du modèle", r["source"] == "frya_entrainement" et r["abstention"] == Faux)

assistant.reinitialiser()
r = assistant.repondre("Pourquoi ne pas entraîner un modèle géant sur Colab ?")
verifier("domaine : Colab", r["source"] == "frya_pourquoi_locale" et r["abstention"] == Faux)

assistant.reinitialiser()
r = assistant.repondre("Où trouver la liste des options en ligne de commande ?")
verifier("domaine : options en ligne de commande", r["source"] == "frython_aide" et r["abstention"] == Faux)

assistant.reinitialiser()
r = assistant.repondre("Comment entraîner mon chien à la maison ?")
verifier("hors domaine proche : entraîner un chien", r["abstention"] == Vrai)

assistant.reinitialiser()
r = assistant.repondre("Comment utiliser la ligne de commande sur Windows ?")
verifier("hors domaine proche : ligne de commande Windows", r["abstention"] == Vrai)

assistant.reinitialiser()
r = assistant.repondre("Qu'est-ce que l'entraînement sportif ?")
verifier("hors domaine proche : entraînement sportif", r["abstention"] == Vrai)

assistant.reinitialiser()
r = assistant.repondre("Comment entraîner une IA à jouer aux échecs ?")
verifier("hors domaine proche : entraîner une IA", r["abstention"] == Vrai)

assistant.reinitialiser()
r = assistant.repondre("Combien coûte Google Colab ?")
verifier("hors domaine proche : prix de Google Colab", r["abstention"] == Vrai)

assistant.reinitialiser()
r = assistant.repondre("Quels modules natifs Frython propose-t-il ?")
verifier("documentation : secours doc", r["abstention"] == Faux et r["source"].commencer_par("doc:") == Vrai)

sans_secours = frya.Assistant(connaissances, modele, reponses, {"base_documentaire": "", "thesaurus": ""})
sans_secours.reinitialiser()
r = sans_secours.repondre("Quels modules natifs Frython propose-t-il ?")
verifier("documentation désactivée : abstention", r["abstention"] == Vrai)

afficher("")
reussis = 0
echoues = 0
pour res dans resultats:
    si res["ok"] == Vrai:
        reussis += 1
    sinon:
        echoues += 1
afficher("Résultat :", reussis, "/", longueur(resultats), "tests réussis")
si echoues > 0:
    afficher("ECHEC :", echoues, "test(s) en échec.")
    systeme.sortie(1)
afficher("Tous les tests passent.")
