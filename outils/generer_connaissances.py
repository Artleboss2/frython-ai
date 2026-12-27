# -*- coding: utf-8 -*-
"""Génère donnees/connaissances.json (sujets vérifiés + 80 paquets fryfri).

Usage : python outils/generer_connaissances.py CHEMIN_README_FRYFRI [SORTIE]
Le README de fryfri fournit la liste vérifiée des 80 paquets.
"""
import json
import re
from pathlib import Path

import sys
if len(sys.argv) < 2:
    sys.exit("Usage : python outils/generer_connaissances.py CHEMIN_README_FRYFRI [SORTIE]")
FRYFRI = Path(sys.argv[1])
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("donnees/connaissances.json")

texte = FRYFRI.read_text(encoding="utf-8")
rows = re.findall(r"^\| `([a-z0-9_]+)` \| (.+) \|$", texte, re.M)
assert len(rows) == 80, len(rows)

OFFICIELS = {
    "statistiques", "geometrie", "probabilites", "chaines", "structures",
    "algorithmes", "fractions", "csv_simple", "dates", "validation",
    "markdown_simple", "unites", "pourcentages",
}
NON_OFFICIELS = {"agents", "langgraph", "pytorch", "scikit_learn", "transformers"}

EXEMPLES = {
    "geometrie": 'importer geometrie\n\nafficher(geometrie.aire_cercle(3))',
    "dates": 'importer dates\n\nafficher(dates.formater_date(2026, 12, 21))',
    "statistiques": 'importer statistiques\n\nafficher(statistiques.moyenne([2, 4, 6]))',
    "probabilites": 'importer probabilites\n\nafficher(probabilites.factorielle(5))',
    "fractions": 'importer fractions\n\nafficher(fractions.simplifier(6, 9))',
    "algorithmes": 'importer algorithmes\n\nafficher(algorithmes.pgcd(12, 18))\nafficher(algorithmes.est_premier(7))',
    "chaines": 'importer chaines\n\nafficher(chaines.inverser("frython"))',
    "csv_simple": 'importer csv_simple\n\nafficher(csv_simple.analyser_texte("nom,age\\nAlice,30"))',
    "validation": 'importer validation\n\nafficher(validation.est_email("alice@exemple.fr"))',
    "markdown_simple": 'importer markdown_simple\n\nafficher(markdown_simple.convertir("# Bonjour"))',
    "unites": 'importer unites\n\nafficher(unites.celsius_vers_fahrenheit(20))',
    "pourcentages": 'importer pourcentages\n\nafficher(pourcentages.pourcentage(25, 200))',
    "structures": 'importer structures\n\npile = structures.Pile()\npile.empiler(1)\npile.empiler(2)\nafficher(pile.depiler())',
    "donnees_json": 'importer donnees_json\n\ndonnees = donnees_json.analyser(\'{"nom": "Alice", "scores": [12, 15]}\')\nafficher(donnees["nom"])',
    "apprentissage": 'importer apprentissage\n\nexemples = [[1, 1], [1, 2], [8, 8], [9, 8]]\netiquettes = ["A", "A", "B", "B"]\nafficher(apprentissage.classer_knn(exemples, etiquettes, [2, 2], 3))',
    "pytorch": 'importer pytorch\n\nx = pytorch.Tenseur([[2.0, -1.0], [4.0, 3.0]], Vrai)\nperte = pytorch.moyenne(pytorch.multiplier(x, x))\npytorch.retropropager(perte)\nafficher(x["grad"])',
    "transformers": 'importer transformers\n\ntokenizer = transformers.Tokenizer(80)\ntokenizer.entrainer(["le chat dort", "le chien dort", "la pomme est rouge"])\nidentifiants = tokenizer.encoder("le chat dort", Vrai)\nafficher(identifiants, tokenizer.decoder(identifiants))\n\nmodele = transformers.ModeleTexte(tokenizer, 8, 2, 1, 42)\nafficher(modele.similarite("le chat dort", "le chat dort"))',
    "langgraph": 'importer langgraph\n\ndef verifier(etat):\n    retourner {"journal": ["vérifié"]}\n\ndef router(etat):\n    retourner "ok" si etat["score"] >= 5 sinon "ko"\n\ndef repondre(etat):\n    retourner {"message": "trouvé"}\n\ndef escalader(etat):\n    retourner {"message": "escaladé"}\n\ngraphe = langgraph.GrapheEtat({"journal": langgraph.reducteur_ajouter}, "exemple")\ngraphe.ajouter_noeud("verifier", verifier)\ngraphe.ajouter_noeud("repondre", repondre)\ngraphe.ajouter_noeud("escalader", escalader)\ngraphe.ajouter_arete(langgraph.DEBUT, "verifier")\ngraphe.ajouter_arete_conditionnelle("verifier", router, {"ok": "repondre", "ko": "escalader"})\ngraphe.ajouter_arete("repondre", langgraph.FIN)\ngraphe.ajouter_arete("escalader", langgraph.FIN)\n\napplication = graphe.finaliser()\nafficher(application.invoke({"score": 7, "journal": []}))',
    "agents": 'importer agents\n\ndef double(entree):\n    retourner chaine(entier(entree) * 2)\n\ndef raisonneur(etat):\n    si etat["observation"] == Rien:\n        retourner {"pensee": "Je double 21.", "outil": "double", "entree": "21"}\n    retourner {"pensee": "J\'ai le résultat.", "reponse": "Le double de 21 est " + etat["observation"] + "."}\n\nboite = agents.BoiteOutils([agents.Outil("double", "Double un nombre entier.", double)])\nagent = agents.Agent(raisonneur, boite)\nresultat = agent.demander("Quel est le double de 21 ?")\nafficher(resultat["reponse"])',
}

ALIAS = {
    "pytorch": ["torch"],
    "transformers": ["huggingface", "hugging face"],
    "scikit_learn": ["sklearn"],
}

AMBIGUS = [
    "dates", "journal", "hasard", "unites", "etats", "chaines", "structures",
    "algorithmes", "probabilites", "statistiques", "fractions", "pourcentages",
    "validation", "suggestions", "matrices", "compteurs", "formules",
    "fonctionnels", "jetons", "chemins", "schemas", "gabarits", "compression",
    "chiffrement", "configuration", "telephones", "videos", "processeur",
    "similarite", "planificateur", "iterateurs",
]

paquets = {}
for nom, description in rows:
    desc = description.replace("`", "")
    # Retire la mention « non officiel » du README : le statut la porte déjà.
    desc = re.sub(r"\s*\(\*\*non officiel\*\*.*\)\s*$", "", desc).strip()
    if nom in OFFICIELS:
        statut = "officiel"
    elif nom == "exemple":
        statut = "exemple"
    elif nom in NON_OFFICIELS:
        statut = "non_officiel"
    else:
        statut = "fryfri"
    entree = {
        "nom": nom,
        "description": desc,
        "statut": statut,
    }
    if nom in ALIAS:
        entree["alias"] = ALIAS[nom]
    if nom in EXEMPLES:
        entree["exemple"] = EXEMPLES[nom]
    paquets[nom] = entree

sujets = [
    # ----- Frya : identité, capacités, limites -----
    {
        "id": "frya_presentation", "theme": "frya",
        "questions": ["Qui es-tu ?", "Tu es qui ?", "Présente-toi", "Qu'est-ce que Frya ?", "C'est quoi Frya ?", "Parle-moi de toi", "Qui est Frya ?"],
        "mots_cles": ["frya", "assistante", "presentation", "identite", "projet", "phrase"],
        "reponse": "Je suis Frya, l'assistante conversationnelle du projet frython-ai. Je réponds uniquement à partir d'une base de connaissances vérifiée sur Frython, ses paquets et ce projet. Je fonctionne entièrement en Frython, sans réseau, et je préfère dire « je ne sais pas » plutôt qu'inventer.",
    },
    {
        "id": "frya_capacites", "theme": "frya",
        "questions": ["Que peux-tu faire ?", "Que sais-tu faire ?", "Quelles sont tes capacités ?", "À quoi sers-tu ?", "Comment peux-tu m'aider ?", "Quels sujets connais-tu ?", "Qu'est-ce que tu sais faire ?"],
        "mots_cles": ["capacites", "peux", "faire", "sais", "sujets", "aide", "role"],
        "reponse": "Je peux :\n- répondre sur Frython (version, installation, commandes, fonctionnement) ;\n- décrire les 80 paquets du dépôt fryfri et donner des exemples vérifiés ;\n- expliquer le projet frython-ai (entraînement, évaluation, architecture) ;\n- tenir une conversation avec mémoire du sujet en cours (relances comme « l'installer » ou « un exemple »).\nJe refuse poliment les sujets hors de ce domaine et je m'abstiens si je n'ai pas de réponse vérifiée.",
    },
    {
        "id": "frya_fonctionnement", "theme": "frya",
        "questions": ["Comment fonctionnes-tu ?", "Comment ça marche Frya ?", "Quelle est ton architecture ?", "Comment tu réponds ?", "Comment fonctionne frython-ai ?"],
        "mots_cles": ["architecture", "fonctionne", "marche", "tfidf", "classification", "regles", "moteur", "etapes", "briques", "expliquer"],
        "reponse": "Frya utilise trois briques, toutes écrites en Frython pur :\n1. classification_texte : une régression logistique entraînée localement pour reconnaître l'intention du message (question, salutation, remerciement, suivi, hors-sujet...) ;\n2. recherche_texte : un index TF-IDF qui retrouve le sujet vérifié le plus proche de la question ;\n3. des règles de dialogue dans le paquet frya : entités paquets, contexte, attente d'une précision, abstention.\nLa réponse vient toujours de donnees/connaissances.json ou de donnees/reponses.json : le modèle n'invente jamais le contenu.",
    },
    {
        "id": "frya_limites", "theme": "frya",
        "questions": ["Quelles sont tes limites ?", "Qu'est-ce que tu ne sais pas faire ?", "Est-ce que tu peux te tromper ?", "Tu es une IA parfaite ?", "Est-ce que tu hallucines ?", "Quels sont tes défauts ?"],
        "mots_cles": ["limites", "parfaite", "tromper", "hallucinations", "domaine", "ferme", "abstention"],
        "reponse": "Aucune IA n'est parfaite et Frya n'est pas un grand modèle de langue. C'est une IA à domaine fermé : elle ne répond que sur Frython, fryfri et frython-ai, et refuse le reste. Pour limiter les erreurs, chaque réponse vient d'une base vérifiée et le moteur s'abstient quand la confiance est trop faible. Si une information manque ou semble fausse, dites-le : je ne fais pas de recherche sur Internet.",
    },
    {
        "id": "frya_hors_domaine", "theme": "frya",
        "questions": ["Quels sujets refuses-tu ?", "Sur quoi ne réponds-tu pas ?", "Pourquoi tu refuses de répondre ?", "Peux-tu parler de politique ?", "Tu peux me donner une recette ?"],
        "mots_cles": ["refuse", "hors", "sujet", "domaine", "politique", "cuisine", "actualite"],
        "reponse": "Je réponds seulement sur Frython, le dépôt de paquets fryfri et le projet frython-ai. Pour tout le reste (actualité, politique, santé, cuisine, culture générale...), je dis que ce n'est pas mon domaine au lieu de risquer une erreur. Reformulez votre question autour de Frython, de ses paquets ou de Frya, et je vous réponds si j'ai une information vérifiée.",
    },
    {
        "id": "frya_intelligence", "theme": "frya",
        "questions": ["Es-tu une vraie IA ?", "Est-ce que tu es intelligente ?", "Es-tu un ChatGPT ?", "Tu es un grand modèle de langue ?", "Quelle IA es-tu ?"],
        "mots_cles": ["vraie", "intelligente", "chatgpt", "grand", "modele", "langue"],
        "reponse": "Je suis une IA conversationnelle à domaine fermé, écrite en Frython : un classifieur d'intentions entraîné localement, une recherche TF-IDF dans une base vérifiée et des règles de dialogue. Je ne suis ni ChatGPT, ni un grand modèle de langue, et je n'ai pas de modèle pré-entraîné : je ne réponds que sur ma base vérifiée et je m'abstiens sinon.",
    },
    {
        "id": "frya_nom", "theme": "frya",
        "questions": ["Pourquoi tu t'appelles Frya ?", "Que veut dire Frya ?", "Pourquoi le nom Frya ?"],
        "mots_cles": ["nom", "appelles", "frya", "veut", "dire"],
        "reponse": "Frya est le nom propre donné à l'assistante du projet frython-ai. Il ne vient pas d'une norme ni d'un organisme extérieur : c'est simplement le nom choisi pour ce projet.",
    },
    {
        "id": "frya_version", "theme": "frya",
        "questions": ["Quelle est ta version ?", "Quelle version de Frya ?", "Tu es en quelle version ?", "Version de Frya"],
        "mots_cles": ["version", "frya"],
        "reponse": "Je suis Frya 1.1.0, l'assistante du projet frython-ai. La date de dernière mise à jour de la base est indiquée dans donnees/connaissances.json (champ date_maj).",
    },
    {
        "id": "frya_creation", "theme": "frya",
        "questions": ["Qui t'a créée ?", "Qui est ton auteur ?", "Qui a fait Frya ?", "Qui a développé Frya ?"],
        "mots_cles": ["auteur", "fait", "cree", "projet", "frython-ai", "artleboss2", "arthur", "godart", "nom", "createur", "origine", "frya"],
        "reponse": "Je fais partie du projet frython-ai, publié par Artleboss2 (Arthur Godart), l'auteur de Frython. Tout le code du projet est écrit en Frython pur et publié sur GitHub.",
    },
    {
        "id": "frya_entrainement", "theme": "frya",
        "questions": ["Comment es-tu entraînée ?", "Comment entraîner Frya ?", "Comment réentraîner le modèle ?", "Quelle est la commande d'entraînement ?", "Où est ton modèle ?"],
        "mots_cles": ["entrainement", "entrainer", "modele", "reentrainer", "commande", "regression", "logistique"],
        "reponse": "L'entraînement existe en deux versions, toutes deux dans le dépôt :\n- local de base (779 exemples) :\n```bash\nfrython entrainer.fy\n```\n- complet (2 556 exemples de donnees/grande_base.json, PyTorch) :\n```bash\npython outils/collecter_sources.py\npython outils/generer_grande_base.py\npython colab/entrainer_colab.py --device auto --sortie colab_resultats\n```\nLe script colab/entrainer_colab.py entraîne la régression logistique (paquet classification_texte, format JSON) et un thésaurus word2vec. Il tourne sur le PC (CPU, environ 55 s pour les intentions) ou sur Google Colab (GPU), où le notebook colab/frython_ai_colab.ipynb installe Frython 3.5.1 et enchaîne tout. Les modèles sont écrits dans modele/intentions.json et modele/thesaurus.json. Lancez les commandes depuis la racine du dépôt frython-ai.",
    },
    {
        "id": "frya_evaluation", "theme": "frya",
        "questions": ["Comment évaluer Frya ?", "Comment savoir si Frya est fiable ?", "Quels sont tes scores ?", "Quelle commande lance les tests ?", "Comment lancer l'évaluation ?"],
        "mots_cles": ["evaluer", "evaluation", "fiable", "scores", "tests", "resultats", "exactitude", "reponses", "verifier", "fiabilite", "qualite", "performances"],
        "reponse": "Lancez depuis la racine du dépôt :\n```bash\nfrython evaluer.fy\n```\nLe script mesure l'exactitude des intentions sur des phrases tenues à l'écart de l'entraînement, la réussite de la recherche de sujets, le taux d'abstention sur des questions hors domaine et des scénarios de conversation multi-tours. Le rapport est écrit dans resultats/evaluation.json. Les tests complémentaires sont dans tests/tests_frya.fy.",
    },
    {
        "id": "frya_discuter", "theme": "frya",
        "questions": ["Comment discuter avec toi ?", "Comment lancer Frya ?", "Comment te parler ?", "Quelle commande pour le chat ?", "Comment démarrer la conversation ?"],
        "mots_cles": ["discuter", "lancer", "parler", "chat", "conversation", "quitter", "aide", "debug"],
        "reponse": "Depuis la racine du dépôt frython-ai :\n```bash\nfrython discuter.fy\n```\nÉcrivez votre message puis Entrée. Commandes utiles : « quitter » pour arrêter, « aide » pour revoir les exemples, « réinitialiser » pour effacer la mémoire. L'option --debug affiche l'intention reconnue, la confiance et la source de la réponse.",
    },
    {
        "id": "frya_memoire", "theme": "frya",
        "questions": ["As-tu de la mémoire ?", "Est-ce que tu te souviens de nos échanges ?", "Comment fonctionne le contexte ?", "Tu retiens ce que je dis ?", "Comment tu fais pour suivre la conversation ?"],
        "mots_cles": ["memoire", "souvenir", "contexte", "session", "ram", "historique", "retiens"],
        "reponse": "Oui, pendant la session : Frya garde en mémoire (RAM) l'historique des messages, le dernier sujet traité, le paquet en cours et une éventuelle attente de précision. C'est ce qui permet de comprendre « installe-le » ou « et un exemple ? ». La mémoire est effacée par « réinitialiser », à la fermeture ou au redémarrage : rien n'est envoyé sur Internet ni enregistré sur le disque.",
    },
    {
        "id": "frya_confidentialite", "theme": "frya",
        "questions": ["Est-ce que tu es connectée à Internet ?", "Mes messages sont-ils envoyés quelque part ?", "Est-ce que Frya fonctionne hors ligne ?", "Est-ce que tu collectes mes données ?"],
        "mots_cles": ["internet", "hors", "ligne", "donnees", "collecte", "messages", "confidentialite", "prive"],
        "reponse": "Non : Frya fonctionne hors ligne. Aucun message n'est envoyé sur Internet et rien n'est enregistré sur le disque pendant la conversation. La mémoire de dialogue est uniquement en RAM et disparaît à la fermeture. Le seul accès disque sert à lire la base, les réponses et le modèle, et à écrire les rapports quand vous lancez les scripts.",
    },
    {
        "id": "frya_ajouter_savoir", "theme": "frya",
        "questions": ["Comment t'ajouter des connaissances ?", "Comment ajouter un sujet dans ta base ?", "Comment enrichir Frya ?", "Comment ajouter une réponse vérifiée ?"],
        "mots_cles": ["ajouter", "connaissances", "base", "sujet", "enrichir", "donnees"],
        "reponse": "Ajoutez un sujet dans donnees/connaissances.json avec un identifiant unique, un thème, des questions d'exemple, des mots-clés et une réponse vérifiée. Ajoutez aussi des phrases d'entraînement pour l'intention « question » dans donnees/intentions.json, puis relancez :\n```bash\nfrython entrainer.fy\n```\nL'index de recherche est reconstruit automatiquement au démarrage. Vérifiez toujours vos sources avant d'ajouter un fait.",
    },
    {
        "id": "frya_donnees", "theme": "frya",
        "questions": ["Où sont stockées les connaissances de Frya ?", "Quels fichiers contient le projet frython-ai ?", "Comment est organisée la base de connaissances ?"],
        "mots_cles": ["fichiers", "organisee", "stockees", "base", "connaissances", "donnees", "structure"],
        "reponse": "Tout est dans le dépôt frython-ai :\n- donnees/connaissances.json : sujets vérifiés, 80 paquets, statuts, alias et noms ambigus ;\n- donnees/intentions.json : phrases d'entraînement par intention ;\n- donnees/reponses.json : formules de politesse, refus et abstention ;\n- donnees/evaluation.json : jeux de test et scénarios ;\n- donnees/grande_base.json : 574 passages et 2 557 exemples d'intentions (généré) ;\n- donnees/base_documentaire.json : 115 passages vérifiés de la documentation (généré) ;\n- modele/intentions.json : modèle entraîné ;\n- modele/thesaurus.json : voisins sémantiques ;\n- resultats/evaluation.json : dernier rapport d'évaluation.\nLes sujets sont indexés au démarrage par TF-IDF ; le modèle est chargé depuis le JSON.",
    },
    {
        "id": "frya_paquets", "theme": "frya",
        "questions": ["Quels paquets as-tu créés pour ton fonctionnement ?", "Quels sont les paquets du projet frython-ai ?", "Quels paquets utilise frython-ai ?", "Comment est construit frython-ai ?"],
        "mots_cles": ["paquets", "projet", "frython-ai", "traitement_texte", "recherche_texte", "classification_texte", "frya", "donnees_json"],
        "reponse": "Le projet frython-ai contient cinq paquets Frython purs dans bibliotheque/ :\n- donnees_json : lecture et écriture JSON (repris de fryfri, inspiré du module json) ;\n- traitement_texte : normalisation, mots vides, racinisation légère, n-grammes (inspiré de NLTK et spaCy) ;\n- recherche_texte : index TF-IDF et BM25 (inspiré de scikit-learn et rank_bm25) ;\n- classification_texte : régression logistique multinomiale creuse, découpe entraînement/test, évaluation, sérialisation JSON (inspiré de scikit-learn) ;\n- frya : moteur de dialogue (inspiré de Rasa et LangChain).\nChaque paquet a son README et sa démonstration.",
    },
    {
        "id": "frya_exemple_programme", "theme": "frya",
        "questions": ["Comment utiliser Frya dans un programme ?", "Comment programmer avec le paquet frya ?", "Exemple d'utilisation de frya ?"],
        "mots_cles": ["utiliser", "programmer", "exemple", "paquet", "frya", "assistant"],
        "reponse": "Le paquet frya expose la classe Assistant :\n```frython\nimporter donnees_json, fichiers, frya\n\nconnaissances = donnees_json.analyser(fichiers.lire_texte(\"donnees/connaissances.json\"))\nreponses = donnees_json.analyser(fichiers.lire_texte(\"donnees/reponses.json\"))\nmodele = donnees_json.analyser(fichiers.lire_texte(\"modele/intentions.json\"))\nassistant = frya.Assistant(connaissances, modele, reponses)\nresultat = assistant.repondre(\"Comment installer geometrie ?\")\nafficher(resultat[\"reponse\"])\n```\nLe résultat contient reponse, intention, confiance, source, entite, abstention et termine. À lancer depuis la racine du dépôt (chemins relatifs).",
    },
    {
        "id": "frya_pourquoi_locale", "theme": "frya",
        "questions": ["Pourquoi une petite IA locale et pas une grosse IA sur Colab ?", "Pourquoi ne pas utiliser Google Colab ?", "Pourquoi ne pas entraîner un grand modèle ?", "Pourquoi une IA à domaine fermé ?"],
        "mots_cles": ["pourquoi", "petite", "locale", "colab", "gpu", "grand", "modele", "domaine", "ferme", "decision"],
        "reponse": "La décision complète est dans docs/DECISION.md. À l'exécution, je reste une petite IA locale à domaine fermé : le PC de développement (Lenovo, Intel Core i5-5300U, 8 Go de RAM, sans GPU) ne peut pas faire tourner un grand modèle de langue, et je fonctionne hors ligne avec des réponses issues d'une base vérifiée et une abstention si la confiance est faible. En revanche, l'entraînement peut utiliser les GPU de Google Colab : le notebook colab/frython_ai_colab.ipynb installe Frython 3.5.1, construit la grande base vérifiée (donnees/grande_base.json) et entraîne le classifieur d'intentions (2 556 exemples) et le thésaurus avec PyTorch. Le même script tourne sur le PC avec colab/entrainer_colab.py --device cpu (environ 55 s). Un grand modèle génératif reste écarté, car il ne garantit pas des réponses vérifiées.",
    },
    {
        "id": "frya_exemple_general", "theme": "frya",
        "questions": ["Donne-moi un exemple", "Un exemple ?", "Montre-moi un exemple", "Tu peux donner un exemple ?", "Exemple d'utilisation"],
        "mots_cles": ["exemple", "utilisation", "montrer", "donner"],
        "reponse": "Je peux donner un exemple vérifié pour plusieurs paquets : geometrie, dates, statistiques, probabilites, fractions, algorithmes, chaines, csv_simple, validation, markdown_simple, unites, pourcentages, structures, donnees_json, apprentissage, pytorch, transformers, langgraph et agents. Dites-moi le nom du paquet, ou demandez par exemple « exemple geometrie ». Je n'ai pas d'exemple vérifié pour tous les paquets.",
    },
    # ----- Frython : présentation, installation, CLI -----
    {
        "id": "frython_definition", "theme": "frython",
        "questions": ["Qu'est-ce que Frython ?", "C'est quoi Frython ?", "Présente Frython", "Parle-moi de Frython", "Qu'est-ce que le langage Frython ?"],
        "mots_cles": ["frython", "langage", "definition", "francais", "programmation"],
        "reponse": "Frython est un langage de programmation en français : sa syntaxe et ses messages d'erreur sont en français (si, sinon, pour, tantque, classe, retourner...). Son exécutable natif est autonome, sans Python : frython.exe fait environ 1,46 Mo. La version actuelle est Frython 3.5.1. Il possède sa propre bibliothèque officielle de 13 paquets et le dépôt de paquets communautaire fryfri.",
    },
    {
        "id": "frython_version", "theme": "frython",
        "questions": ["Quelle est la version de Frython ?", "Quelle version de Frython ?", "Version de Frython ?", "Quelle version Frython ?"],
        "mots_cles": ["version", "frython", "actuelle", "voir"],
        "reponse": "La version de référence de ce dépôt est Frython 3.5.1. Pour vérifier votre installation :\n```bash\nfrython --version\n```\nLa sortie commence par « Frython 3.5.1 — Python en français 🐓 (natif, sans Python) ».",
    },
    {
        "id": "frython_auteur", "theme": "frython",
        "questions": ["Qui a créé Frython ?", "Qui est l'auteur de Frython ?", "Qui a inventé Frython ?", "Qui développe Frython ?", "Qui est le créateur de Frython ?", "Qui a créé le langage Frython ?", "Qui a fait Frython ?"],
        "mots_cles": ["auteur", "createur", "cree", "invente", "developpe", "arthur", "godart", "artleboss2", "frython", "nom", "fait"],
        "reponse": "Frython a été créé par Arthur Godart (compte GitHub Artleboss2). Le projet, sa documentation et le dépôt fryfri sont publiés sous le compte GitHub Artleboss2.",
    },
    {
        "id": "frython_histoire", "theme": "frython",
        "questions": ["Quand Frython a-t-il été créé ?", "Quelle est l'histoire de Frython ?", "Depuis quand existe Frython ?", "Quelles sont les dates des versions de Frython ?", "Quelles versions de Frython existent ?"],
        "mots_cles": ["histoire", "date", "creation", "quand", "versions", "sortie", "existe"],
        "reponse": "Je n'ai pas de date de création vérifiée dans ma base, donc je ne l'invente pas. Ce que je sais avec certitude : la version documentée dans ce dépôt est Frython 3.5.1, et le projet est publié par Artleboss2 (Arthur Godart). L'historique complet des versions se trouve dans les releases GitHub du dépôt Artleboss2/frython.",
    },
    {
        "id": "frython_installation", "theme": "installation",
        "questions": ["Comment installer Frython ?", "Comment télécharger Frython ?", "Où télécharger Frython ?", "Comment installer Frython sur Windows ?", "Installation de Frython", "Comment obtenir Frython ?", "Comment installer Frython sur mon PC ?", "Comment bien installer Frython ?"],
        "mots_cles": ["installer", "installation", "telecharger", "windows", "frython"],
        "reponse": "Sur Windows, téléchargez l'installateur ou l'exécutable depuis la page https://frython.dev/download/ ou les releases GitHub Artleboss2/frython :\n- Frython-Setup-3.5.1.exe : installateur (Inno Setup 6.6), sans droits administrateur ; il ajoute frython.exe au PATH, associe les fichiers .fy et copie exemples, documentation et les 13 paquets officiels ;\n- frython.exe : exécutable natif autonome (environ 1,46 Mo).\nVérifiez ensuite avec frython --version.",
    },
    {
        "id": "frython_installateur", "theme": "installation",
        "questions": ["Que fait l'installateur Windows de Frython ?", "Comment fonctionne Frython-Setup ?", "Qu'est-ce que Frython-Setup-3.5.1.exe ?"],
        "mots_cles": ["installateur", "setup", "windows", "inno", "path", "installe", "role", "sert", "fait", "frython"],
        "reponse": "Frython-Setup-3.5.1.exe est l'installateur Windows de Frython (Inno Setup 6.6, thème sombre). Il installe pour l'utilisateur courant, sans droits administrateur. Il ajoute frython.exe au PATH, associe les fichiers .fy, et copie les exemples, la documentation et les 13 paquets officiels de bibliotheque/. Il installe aussi fryfri.exe, le binaire compagnon de gestion des paquets.",
    },
    {
        "id": "frython_fichiers_release", "theme": "installation",
        "questions": ["Quels fichiers sont publiés avec Frython 3.5.1 ?", "Qu'est-ce que SHA256SUMS.txt ?", "Que contient la release Frython ?"],
        "mots_cles": ["release", "fichiers", "sha256sums", "empreintes", "publie", "telechargement"],
        "reponse": "La release 3.5.1 publie : Frython-Setup-3.5.1.exe (installateur), frython.exe (exécutable natif autonome), fryfri.exe (binaire compagnon pour les paquets) et SHA256SUMS.txt (empreintes SHA-256 des fichiers publiés). L'installateur ajoute frython.exe et fryfri.exe au PATH.",
    },
    {
        "id": "frython_site", "theme": "frython",
        "questions": ["Quel est le site officiel de Frython ?", "Où trouver la documentation Frython ?", "Où est la doc de Frython ?", "Adresse du site Frython"],
        "mots_cles": ["site", "documentation", "doc", "officiel", "web", "url", "adresse"],
        "reponse": "Le site est https://frython.dev (page de téléchargement : https://frython.dev/download/). La documentation est aussi dans le dépôt GitHub Artleboss2/frython : documentation.md, README.md, llms-full.txt et bibliotheque/README.md.",
    },
    {
        "id": "frython_python", "theme": "frython",
        "questions": ["Frython utilise-t-il Python ?", "Est-ce que Frython a besoin de Python ?", "Quelle est la différence entre Frython et Python ?", "Frython est-il compatible Python ?"],
        "mots_cles": ["python", "besoin", "compatible", "difference", "autonome", "natif"],
        "reponse": "Non, l'exécutable natif de Frython est autonome et ne demande pas Python installé. Frython reprend une syntaxe proche de Python mais avec des mots-clés français (si, sinon, pour, tantque, classe, retourner, Vrai, Faux, Rien...). Frython 3.5.1 peut aussi importer des modules .py compatibles et des paquets utilisateur .fy, selon la documentation du dépôt.",
    },
    {
        "id": "frython_executer", "theme": "frython",
        "questions": ["Comment exécuter un programme Frython ?", "Comment lancer un fichier .fy ?", "Comment lancer du code Frython ?", "Comment écrire un programme Frython ?"],
        "mots_cles": ["executer", "lancer", "programme", "fichier", "fy", "code"],
        "reponse": "Créez un fichier avec l'extension .fy, par exemple bonjour.fy :\n```frython\nafficher(\"Bonjour !\")\n```\nPuis lancez-le :\n```bash\nfrython bonjour.fy\n```\nPour du code court en ligne de commande : frython -c \"afficher(1 + 1)\". Pour découvrir les mots-clés : frython --mots-cles.",
    },
    {
        "id": "frython_syntaxe", "theme": "frython",
        "questions": ["Comment écrire une boucle en Frython ?", "Comment déclarer une fonction en Frython ?", "Quels sont les mots-clés de Frython ?", "Comment fonctionne la syntaxe Frython ?"],
        "mots_cles": ["syntaxe", "boucle", "fonction", "mots-cles", "classe", "indentation"],
        "reponse": "La syntaxe Frython est en français, avec indentation comme Python :\n```frython\nclasse Chien:\n    def __init__(soi, nom):\n        soi.nom = nom\n    def aboyer(soi):\n        retourner soi.nom + \" dit wouf\"\n\npour i dans intervalle(3):\n    si i % 2 == 0:\n        afficher(i)\n```\nMots-clés courants : si, sinon, pour, dans, tantque, classe, def (ou déf), retourner, essayer, sauf, lever, Vrai, Faux, Rien. La liste complète s'affiche avec frython --mots-cles.",
    },
    {
        "id": "frython_afficher", "theme": "frython",
        "questions": ["Comment afficher du texte en Frython ?", "À quoi sert afficher ?", "Comment afficher une variable ?"],
        "mots_cles": ["afficher", "texte", "variable", "console"],
        "reponse": "Utilisez la fonction afficher :\n```frython\nafficher(\"Bonjour\")\nnom = \"Frython\"\nafficher(\"Salut\", nom, 3)\n```\nafficher accepte plusieurs arguments et les sépare par une espace.",
    },
    {
        "id": "frython_types", "theme": "frython",
        "questions": ["Quels sont les types de données en Frython ?", "Quels types existe-t-il en Frython ?", "Comment convertir un nombre en texte en Frython ?"],
        "mots_cles": ["types", "donnees", "convertir", "chaine", "entier", "decimal", "booleen", "liste", "dictionnaire", "valeurs", "variables", "manipuler"],
        "reponse": "Les types principaux s'affichent avec type(valeur) : entier, décimal, chaîne, booléen (Vrai, Faux), liste, dictionnaire, ensemble, tuple et rien (Rien). Les conversions usuelles sont entier(...), decimal(...) et chaine(...) ; par exemple chaine(42) donne \"42\".",
    },
    {
        "id": "frython_erreurs", "theme": "frython",
        "questions": ["Comment gérer les erreurs en Frython ?", "Comment utiliser essayer et sauf ?", "Comment afficher un message d'erreur en Frython ?"],
        "mots_cles": ["erreurs", "essayer", "sauf", "lever", "gerer", "valeur"],
        "reponse": "Utilisez essayer / sauf, avec des erreurs nommées en français :\n```frython\nessayer:\n    nombre = entier(\"abc\")\nsauf ErreurValeur comme e:\n    afficher(\"Valeur invalide :\", e)\n```\nVous pouvez aussi déclencher une erreur avec lever ErreurValeur(\"message\"). Exemples d'erreurs : ErreurValeur, ErreurType, ErreurIndex, ErreurNom, ErreurCle.",
    },
    {
        "id": "frython_bibliotheque", "theme": "paquets",
        "questions": ["Quelle est la bibliothèque officielle de Frython ?", "Quels sont les paquets officiels de Frython ?", "Combien de paquets officiels existe-t-il ?", "Quels paquets sont livrés avec Frython ?", "Quels sont les paquets officiels ?", "Quels sont les 13 paquets officiels ?", "Liste des paquets officiels"],
        "mots_cles": ["bibliotheque", "officiels", "officielle", "paquets", "livres", "combien"],
        "reponse": "Frython est livré avec 13 paquets officiels dans bibliotheque/ : algorithmes, chaines, csv_simple, dates, fractions, geometrie, markdown_simple, pourcentages, probabilites, statistiques, structures, unites et validation. Ils s'importent directement avec importer <nom>. Exemple : importer geometrie ; afficher(geometrie.aire_cercle(3)).",
    },
    {
        "id": "frython_paquet_importer", "theme": "paquets",
        "questions": ["Comment importer un paquet en Frython ?", "Comment utiliser un paquet Frython ?", "Quelle est la syntaxe de importer ?"],
        "mots_cles": ["importer", "import", "utiliser", "paquet", "syntaxe", "chemin", "recherche"],
        "reponse": "Utilisez importer :\n```frython\nimporter geometrie\nimporter dates\n\nafficher(geometrie.aire_cercle(3))\nafficher(dates.formater_date(2026, 12, 21))\n```\nPour un paquet installé avec frython --install NOM, l'import se fait avec importer NOM. Les chemins de recherche sont : dossier du script, dossier courant, bibliotheque/, FRYTHONPATH et ~/.frython/paquets.",
    },
    {
        "id": "frython_paquet_installer", "theme": "paquets",
        "questions": ["Comment installer un paquet Frython ?", "Comment installer un paquet de fryfri ?", "Commande pour installer un paquet ?", "Comment ajouter un paquet ?"],
        "mots_cles": ["installer", "installation", "ajouter", "paquet", "fryfri", "install"],
        "reponse": "Pour installer le paquet {entite} depuis le dépôt fryfri :\n```bash\nfrython --install {entite}\n```\nLe nom se donne sans .fy. On peut installer plusieurs paquets à la fois : frython --install geometrie dates. Vérifiez ensuite avec frython --paquets.",
        "reponse_sans_entite": "Pour installer un paquet du dépôt fryfri, utilisez frython --install NOM, avec le nom sans .fy (exemple : frython --install geometrie). On peut installer plusieurs paquets à la fois et vérifier avec frython --paquets.\nQuel paquet voulez-vous installer ?",
        "demande_entite": True,
    },
    {
        "id": "frython_paquet_retirer", "theme": "paquets",
        "questions": ["Comment désinstaller un paquet Frython ?", "Comment retirer un paquet ?", "Comment supprimer un paquet installé ?", "Commande pour désinstaller un paquet ?"],
        "mots_cles": ["desinstaller", "retirer", "supprimer", "paquet", "enlever"],
        "reponse": "Pour désinstaller le paquet {entite} :\n```bash\nfrython --retirer-paquet {entite}\n```\nL'alias fryfri --desinstaller {entite} fait la même chose.",
        "reponse_sans_entite": "Pour désinstaller un paquet installé, utilisez frython --retirer-paquet NOM (ou fryfri --desinstaller NOM).\nQuel paquet voulez-vous désinstaller ?",
        "demande_entite": True,
    },
    {
        "id": "frython_paquet_creer", "theme": "paquets",
        "questions": ["Comment créer un paquet Frython ?", "Comment créer mon propre paquet ?", "Comment fabriquer un paquet fryfri ?", "Comment publier un paquet ?"],
        "mots_cles": ["creer", "paquet", "fabriquer", "publier", "fryfri", "propre", "pull", "request"],
        "reponse": "Pour créer un paquet autonome sans Python :\n```bash\nfryfri --creer-paquet CHEMIN [NOM]\n```\nCHEMIN peut être un dossier source/ (format du dépôt), un dossier contenant __init__.fy, un paquet installé <nom>/<nom>.fy ou un fichier .fy seul. La commande écrit <nom>.fy (script d'installation et code encodé dans des commentaires #|) dans le dossier du paquet ou à côté. Pour publier, forkez le dépôt Artleboss2/fryfri, ajoutez votre paquet dans une branche et ouvrez une pull request : les contrôles GitHub Actions vérifient le code avant fusion.",
    },
    {
        "id": "frython_paquet_maj", "theme": "paquets",
        "questions": ["Comment mettre à jour un paquet ?", "Comment mettre à jour ses paquets Frython ?", "Comment mettre à jour frython et fryfri ?", "Commande pour mettre à jour les paquets ?"],
        "mots_cles": ["jour", "maj", "updater", "mise", "paquets", "frython", "fryfri", "actualiser"],
        "reponse": "Pour mettre à jour le paquet {entite} et les autres paquets installés présents dans fryfri :\n```bash\nfryfri --updater-paquets\n```\nLes paquets locaux absents du dépôt sont ignorés. Pour mettre à jour frython.exe et fryfri.exe ensemble : frython --update (SHA-256 vérifié, sans curl).",
        "reponse_sans_entite": "Pour mettre à jour tous les paquets installés présents dans le dépôt fryfri :\n```bash\nfryfri --updater-paquets\n```\nLes paquets locaux absents du dépôt sont ignorés. Pour mettre à jour frython.exe et fryfri.exe ensemble : frython --update (SHA-256 vérifié, sans curl).",
    },
    {
        "id": "frython_paquet_local", "theme": "paquets",
        "questions": ["Comment ajouter un paquet local ?", "Comment installer un paquet depuis un dossier ?", "Comment ajouter un fichier .fy ?", "Comment utiliser --ajouter-paquet ?"],
        "mots_cles": ["ajouter", "local", "dossier", "fichier", "ajouter-paquet", "installer", "option", "disque", "sert"],
        "reponse": "Utilisez frython --ajouter-paquet CHEMIN :\n```bash\nfrython --ajouter-paquet .\\mon_paquet\n```\nCHEMIN peut être un dossier contenant __init__.fy, un dossier <nom>/<nom>.fy ou un fichier .fy seul. Pour un paquet local pendant le développement, vous pouvez aussi importer depuis bibliotheque/ à la racine du projet.",
    },
    {
        "id": "frython_paquet_lister", "theme": "paquets",
        "questions": ["Comment lister les paquets installés ?", "Comment voir mes paquets Frython ?", "Comment lister les paquets disponibles dans fryfri ?", "Quelle commande pour voir les paquets ?"],
        "mots_cles": ["lister", "liste", "paquets", "installes", "disponibles", "voir", "commande"],
        "reponse": "Commandes utiles :\n- frython --paquets ou fryfri --liste-mes-paquets : paquets installés et chemins ;\n- fryfri --liste-paquets : paquets disponibles dans le dépôt fryfri ;\n- frython --install NOM : installe un paquet du dépôt (nom sans .fy) ;\n- frython --retirer-paquet NOM : désinstalle un paquet.",
    },
    {
        "id": "frython_aide", "theme": "frython",
        "questions": ["Comment afficher l'aide de Frython ?", "Quelles sont les commandes de Frython ?", "Comment voir les options de frython ?", "Affiche l'aide de frython"],
        "mots_cles": ["aide", "commandes", "options", "cli", "mots-cles", "ligne", "trouver", "afficher"],
        "reponse": "Les commandes principales de Frython 3.5.1 :\n- frython fichier.fy : exécute un programme ;\n- frython -c \"code\" : exécute du code court ;\n- frython --version, --aide, --mots-cles ;\n- frython --install NOM : installe un paquet de fryfri (nom sans .fy) ;\n- frython --ajouter-paquet CHEMIN : installe un paquet local ;\n- frython --paquets : liste les paquets installés ;\n- frython --retirer-paquet NOM : désinstalle ;\n- frython --update : met à jour frython.exe et fryfri.exe (SHA-256 vérifié).",
    },
    # ----- fryfri -----
    {
        "id": "fryfri_definition", "theme": "fryfri",
        "questions": ["Qu'est-ce que fryfri ?", "C'est quoi fryfri ?", "À quoi sert fryfri ?", "Parle-moi de fryfri"],
        "mots_cles": ["fryfri", "depot", "paquets", "pypi", "installer", "github", "definition"],
        "reponse": "fryfri est le dépôt officiel des paquets Frython (.fy), hébergé sur GitHub sous Artleboss2/fryfri. Comme PyPI pour Python, il permet d'installer des paquets avec frython --install NOM. Chaque paquet est un fichier autonome paquets/<nom>/<nom>.fy contenant son script d'installation Frython et son code. Tout le monde peut forker le dépôt et proposer un paquet par pull request, avec des contrôles GitHub Actions automatiques.",
    },
    {
        "id": "fryfri_nombre_paquets", "theme": "fryfri",
        "questions": ["Combien de paquets contient fryfri ?", "Combien de paquets dans le dépôt fryfri ?", "Combien de paquets sont disponibles ?"],
        "mots_cles": ["combien", "paquets", "fryfri", "disponibles", "nombre"],
        "reponse": "Le dépôt fryfri contient 80 paquets : les 13 paquets officiels, le paquet exemple, et 66 paquets 100 % Frython (aucun appel Python) — dont 50 inspirés de bibliothèques Python (5 marqués non officiels) et 6 paquets utilitaires.",
    },
    {
        "id": "fryfri_non_officiels", "theme": "fryfri",
        "questions": ["Quels sont les paquets non officiels de fryfri ?", "Quels paquets ne sont pas officiels ?", "Quels sont les 5 paquets non officiels ?"],
        "mots_cles": ["non", "officiels", "cinq", "paquets", "agents", "langgraph", "pytorch", "scikit_learn", "transformers"],
        "reponse": "Cinq paquets de fryfri sont marqués non officiels (écrits par Artleboss2, sans affiliation avec les projets d'origine) : agents, langgraph, pytorch, scikit_learn et transformers. Ils sont écrits en Frython pur : pytorch propose tenseurs, différentiation automatique et petits réseaux ; transformers propose un tokenizer BPE, de l'attention et des encodeurs de texte ; langgraph propose des graphes d'états ; scikit_learn et agents complètent l'apprentissage et les agents à outils.",
    },
    {
        "id": "fryfri_inspires", "theme": "fryfri",
        "questions": ["Quels paquets fryfri sont inspirés de bibliothèques Python ?", "Quels paquets Python ont été traduits en Frython ?", "Quelles bibliothèques Python sont imitées ?"],
        "mots_cles": ["inspires", "bibliotheques", "python", "traduits", "imitees", "pytorch", "transformers", "frya"],
        "reponse": "fryfri contient 50 paquets inspirés de bibliothèques Python, réécrits en Frython pur. Exemples : pytorch (PyTorch), transformers (Hugging Face Transformers), scikit_learn et apprentissage (scikit-learn), langgraph (LangGraph), donnees_json (json), analyse_numerique (scipy), gabarits (Jinja2), matrices (numpy), tableaux_donnees (pandas), requetes_sql (sqlite3, SQLAlchemy), schemas (pydantic), graphiques_texte (matplotlib), graphes (networkx), donnees_fictives (Faker). Le projet frython-ai suit aussi cette démarche : traitement_texte s'inspire de NLTK et spaCy, recherche_texte de scikit-learn et rank_bm25, classification_texte de scikit-learn, et le moteur de dialogue de Rasa et LangChain.",
    },
]

connaissances = {
    "nom": "Frya",
    "version": "1.0",
    "date_maj": "2026-12-26",
    "sources": [
        "Dépôt frython (Artleboss2/frython) : README.md, documentation.md, bibliotheque/README.md",
        "Dépôt fryfri (Artleboss2/fryfri) : README.md (80 paquets)",
        "Projet frython-ai : code et tests de ce dépôt",
    ],
    "statuts": {
        "officiel": "paquet officiel, fourni avec Frython (dossier bibliotheque/) et publié aussi dans fryfri",
        "fryfri": "paquet du dépôt fryfri (écrit en Frython pur)",
        "non_officiel": "paquet non officiel de fryfri, écrit par Artleboss2",
        "exemple": "paquet exemple de fryfri",
    },
    "ambigus": AMBIGUS,
    "ambigus_forts": ["exemple"],
    "sujets": sujets,
    "paquets": paquets,
}

# Vérifications de cohérence avant écriture.
ids = [s["id"] for s in sujets]
assert len(ids) == len(set(ids)), "identifiants de sujets en double"
for s in sujets:
    for cle in ("id", "theme", "questions", "mots_cles", "reponse"):
        assert cle in s, (s.get("id"), cle)
    if "{entite}" in s["reponse"]:
        assert "reponse_sans_entite" in s, s["id"]
assert len(paquets) == 80
for nom, p in paquets.items():
    if p["statut"] == "officiel":
        assert nom in OFFICIELS
    assert p["description"], nom
    assert "`" not in p["description"], nom
assert len(EXEMPLES) == 19, len(EXEMPLES)

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(connaissances, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("OK", len(sujets), "sujets,", len(paquets), "paquets,", len(EXEMPLES), "exemples")
