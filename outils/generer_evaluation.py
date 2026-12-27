# -*- coding: utf-8 -*-
"""Génère donnees/evaluation.json (jeux tenus à l'écart + scénarios).

Usage : python outils/generer_evaluation.py [SORTIE]
Lit donnees/connaissances.json (lancé depuis la racine du dépôt).
"""
import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("donnees/evaluation.json")

intentions = [
    # question
    {"texte": "frython, c'est un langage fait pour quoi ?", "intention": "question"},
    {"texte": "comment savoir quelle version de frython j'utilise ?", "intention": "question"},
    {"texte": "le créateur de frython s'appelle comment ?", "intention": "question"},
    {"texte": "frython a vu le jour en quelle année ?", "intention": "question"},
    {"texte": "où puis-je récupérer l'installateur windows de frython ?", "intention": "question"},
    {"texte": "que contient le fichier sha256sums.txt ?", "intention": "question"},
    {"texte": "est-ce qu'il faut installer python pour utiliser frython ?", "intention": "question"},
    {"texte": "comment on lance un script .fy ?", "intention": "question"},
    {"texte": "comment écrire une classe avec la syntaxe frython ?", "intention": "question"},
    {"texte": "à quoi sert la fonction afficher ?", "intention": "question"},
    {"texte": "quels types de données frython reconnaît-il ?", "intention": "question"},
    {"texte": "comment utiliser essayer et sauf ?", "intention": "question"},
    {"texte": "quels sont les paquets de la bibliothèque officielle ?", "intention": "question"},
    {"texte": "comment installer un paquet qui s'appelle geometrie ?", "intention": "question"},
    {"texte": "comment se débarrasser d'un paquet installé ?", "intention": "question"},
    {"texte": "comment fabriquer un paquet frython autonome ?", "intention": "question"},
    {"texte": "comment mettre à jour tous mes paquets ?", "intention": "question"},
    {"texte": "comment lister les paquets disponibles sur fryfri ?", "intention": "question"},
    {"texte": "fryfri, c'est quoi exactement ?", "intention": "question"},
    {"texte": "combien de paquets sont référencés sur fryfri ?", "intention": "question"},
    {"texte": "quels sont les paquets fryfri inspirés de bibliothèques python ?", "intention": "question"},
    {"texte": "comment tu reconnais l'intention de mon message ?", "intention": "question"},
    {"texte": "est-ce que tu gardes en mémoire le fil de la discussion ?", "intention": "question"},
    {"texte": "comment lancer l'entraînement de ton modèle ?", "intention": "question"},
    {"texte": "comment vérifier tes performances ?", "intention": "question"},
    {"texte": "pourquoi tu n'es pas un grand modèle de langue ?", "intention": "question"},
    {"texte": "est-ce que frya envoie mes messages à un serveur ?", "intention": "question"},
    {"texte": "comment ajouter un nouveau sujet vérifié dans ta base ?", "intention": "question"},
    {"texte": "à quoi sert le paquet classification_texte ?", "intention": "question"},
    {"texte": "comment discuter avec toi dans le terminal ?", "intention": "question"},
    # salutation
    {"texte": "bonjour à tous", "intention": "salutation"},
    {"texte": "bonsoir frya !", "intention": "salutation"},
    {"texte": "slt", "intention": "salutation"},
    {"texte": "hey frya", "intention": "salutation"},
    {"texte": "coucou, ça fait plaisir", "intention": "salutation"},
    {"texte": "bonjour, je viens discuter", "intention": "salutation"},
    # etat
    {"texte": "comment tu vas aujourd'hui ?", "intention": "etat"},
    {"texte": "tu vas bien en ce moment ?", "intention": "etat"},
    {"texte": "ça se passe bien pour toi ?", "intention": "etat"},
    {"texte": "comment va ton moral ?", "intention": "etat"},
    {"texte": "tu es d'attaque ?", "intention": "etat"},
    {"texte": "comment ça roule frya ?", "intention": "etat"},
    {"texte": "tu tiens le coup ?", "intention": "etat"},
    # remerciement
    {"texte": "merci pour cette réponse claire", "intention": "remerciement"},
    {"texte": "je te remercie beaucoup", "intention": "remerciement"},
    {"texte": "merci pour le coup de main", "intention": "remerciement"},
    {"texte": "super, merci pour l'exemple", "intention": "remerciement"},
    {"texte": "merci bien pour votre aide", "intention": "remerciement"},
    {"texte": "enfin une réponse claire, merci", "intention": "remerciement"},
    {"texte": "mille mercis frya", "intention": "remerciement"},
    # au_revoir
    {"texte": "allez, au revoir !", "intention": "au_revoir"},
    {"texte": "je dois y aller, à plus", "intention": "au_revoir"},
    {"texte": "bonne fin de journée", "intention": "au_revoir"},
    {"texte": "salut, à la prochaine", "intention": "au_revoir"},
    {"texte": "ciao frya", "intention": "au_revoir"},
    {"texte": "on se revoit plus tard", "intention": "au_revoir"},
    {"texte": "je ferme, au revoir", "intention": "au_revoir"},
    # suivi
    {"texte": "et l'utiliser ?", "intention": "suivi"},
    {"texte": "et le désinstaller alors ?", "intention": "suivi"},
    {"texte": "tu peux me montrer ?", "intention": "suivi"},
    {"texte": "et pour la mise à jour ?", "intention": "suivi"},
    {"texte": "et son créateur ?", "intention": "suivi"},
    {"texte": "et quelle version ?", "intention": "suivi"},
    {"texte": "et ça sert à quoi ?", "intention": "suivi"},
    {"texte": "développe un peu", "intention": "suivi"},
    {"texte": "et pour le publier ?", "intention": "suivi"},
    {"texte": "et les paquets officiels ?", "intention": "suivi"},
    {"texte": "et un exemple pour ce paquet ?", "intention": "suivi"},
    {"texte": "et si je l'installe ?", "intention": "suivi"},
    {"texte": "et ensuite on fait quoi ?", "intention": "suivi"},
    {"texte": "et sa documentation ?", "intention": "suivi"},
    {"texte": "montre-moi un exemple", "intention": "suivi"},
    {"texte": "et le retirer ?", "intention": "suivi"},
    # mecontentement
    {"texte": "ta réponse est complètement à côté", "intention": "mecontentement"},
    {"texte": "ce n'est vraiment pas ce que je voulais", "intention": "mecontentement"},
    {"texte": "tu me racontes des bêtises", "intention": "mecontentement"},
    {"texte": "ça ne fonctionne pas du tout", "intention": "mecontentement"},
    {"texte": "je suis très mécontent", "intention": "mecontentement"},
    {"texte": "réponse hors sujet", "intention": "mecontentement"},
    {"texte": "n'importe quoi", "intention": "mecontentement"},
    {"texte": "tu n'as rien compris", "intention": "mecontentement"},
    # confirmation
    {"texte": "oui, c'est bien ça", "intention": "confirmation"},
    {"texte": "d'accord, continue", "intention": "confirmation"},
    {"texte": "ok, parfait", "intention": "confirmation"},
    {"texte": "oui, exactement", "intention": "confirmation"},
    {"texte": "ouais ça marche", "intention": "confirmation"},
    {"texte": "oui c'est tout à fait ça", "intention": "confirmation"},
    {"texte": "volontiers, avec plaisir", "intention": "confirmation"},
    # annulation
    {"texte": "non, finalement non", "intention": "annulation"},
    {"texte": "non, laisse tomber", "intention": "annulation"},
    {"texte": "annule tout", "intention": "annulation"},
    {"texte": "pas besoin finalement", "intention": "annulation"},
    {"texte": "non, pas maintenant", "intention": "annulation"},
    {"texte": "laisse, j'ai trouvé", "intention": "annulation"},
    {"texte": "stop, on arrête", "intention": "annulation"},
    # hors_sujet
    {"texte": "quelle est la hauteur de la tour eiffel", "intention": "hors_sujet"},
    {"texte": "comment cuire un riz parfait", "intention": "hors_sujet"},
    {"texte": "qui a gagné le tournoi de tennis", "intention": "hors_sujet"},
    {"texte": "donne-moi la traduction de pomme en allemand", "intention": "hors_sujet"},
    {"texte": "raconte-moi une histoire de dragons", "intention": "hors_sujet"},
    {"texte": "quel est le prix d'un iphone", "intention": "hors_sujet"},
    {"texte": "comment faire du vélo sans tomber", "intention": "hors_sujet"},
    {"texte": "qui était cléopâtre", "intention": "hors_sujet"},
    {"texte": "quels sont les ingrédients d'une pizza", "intention": "hors_sujet"},
    {"texte": "combien de temps dure un vol paris new york", "intention": "hors_sujet"},
    {"texte": "explique-moi le réchauffement climatique", "intention": "hors_sujet"},
    {"texte": "donne-moi un exercice de mathématiques", "intention": "hors_sujet"},
    {"texte": "qui chante cette chanson", "intention": "hors_sujet"},
    {"texte": "comment ouvrir un compte en banque", "intention": "hors_sujet"},
    {"texte": "quel est le résultat du loto", "intention": "hors_sujet"},
    {"texte": "comment faire pousser des tomates", "intention": "hors_sujet"},
    {"texte": "où acheter des chaussures", "intention": "hors_sujet"},
    {"texte": "comment fonctionne un moteur à essence", "intention": "hors_sujet"},
    {"texte": "qui est le meilleur joueur de football", "intention": "hors_sujet"},
    {"texte": "quel film regarder ce soir", "intention": "hors_sujet"},
    {"texte": "comment écrire une lettre de motivation", "intention": "hors_sujet"},
    {"texte": "combien de calories dans une pomme", "intention": "hors_sujet"},
    {"texte": "quelle est la langue parlée au brésil", "intention": "hors_sujet"},
    {"texte": "raconte-moi la mythologie grecque", "intention": "hors_sujet"},
    {"texte": "comment apprendre à dessiner", "intention": "hors_sujet"},
]

questions = [
    {"texte": "peux-tu te présenter en une phrase ?", "sujet": "frya_presentation"},
    {"texte": "que peux-tu m'apporter comme aide ?", "sujet": "frya_capacites"},
    {"texte": "explique-moi les étapes de ton fonctionnement", "sujet": "frya_fonctionnement"},
    {"texte": "est-ce que tu as des limites ?", "sujet": "frya_limites"},
    {"texte": "quels sujets sont hors de ta portée ?", "sujet": "frya_hors_domaine"},
    {"texte": "es-tu une grande IA comme chatgpt ?", "sujet": "frya_intelligence"},
    {"texte": "d'où vient le nom frya ?", "sujet": "frya_nom"},
    {"texte": "quelle est la version du logiciel frya ?", "sujet": "frya_version"},
    {"texte": "quel est le nom de l'auteur de frya ?", "sujet": "frya_creation"},
    {"texte": "comment se déroule l'entraînement du modèle ?", "sujet": "frya_entrainement"},
    {"texte": "comment vérifier que tes réponses sont fiables ?", "sujet": "frya_evaluation"},
    {"texte": "comment démarrer une conversation avec toi ?", "sujet": "frya_discuter"},
    {"texte": "est-ce que tu gardes la conversation en mémoire ?", "sujet": "frya_memoire"},
    {"texte": "est-ce que frya collecte mes informations personnelles ?", "sujet": "frya_confidentialite"},
    {"texte": "comment enrichir ta base avec un nouveau fait ?", "sujet": "frya_ajouter_savoir"},
    {"texte": "dans quels fichiers sont rangées tes connaissances ?", "sujet": "frya_donnees"},
    {"texte": "quels modules composent le projet frython-ai ?", "sujet": "frya_paquets"},
    {"texte": "comment appeler frya depuis un autre programme ?", "sujet": "frya_exemple_programme"},
    {"texte": "pourquoi ne pas entraîner un modèle géant sur colab ?", "sujet": "frya_pourquoi_locale"},
    {"texte": "un exemple concret d'utilisation ?", "sujet": "frya_exemple_general"},
    {"texte": "en quoi le langage frython consiste-t-il ?", "sujet": "frython_definition"},
    {"texte": "peux-tu me dire le numéro de la version actuelle de frython ?", "sujet": "frython_version"},
    {"texte": "quel est le nom de l'auteur de frython ?", "sujet": "frython_auteur"},
    {"texte": "à quelle date frython est-il apparu ?", "sujet": "frython_histoire"},
    {"texte": "où télécharger l'application frython pour windows ?", "sujet": "frython_installation"},
    {"texte": "quel est le rôle de l'installateur frython ?", "sujet": "frython_installateur"},
    {"texte": "que trouve-t-on dans la release de frython ?", "sujet": "frython_fichiers_release"},
    {"texte": "sur quel site web aller pour frython ?", "sujet": "frython_site"},
    {"texte": "est-ce que frython nécessite python ?", "sujet": "frython_python"},
    {"texte": "quelle commande lance un programme frython ?", "sujet": "frython_executer"},
    {"texte": "à quoi ressemble une boucle en frython ?", "sujet": "frython_syntaxe"},
    {"texte": "comment faire pour afficher quelque chose en frython ?", "sujet": "frython_afficher"},
    {"texte": "quels types de valeurs frython reconnaît-il ?", "sujet": "frython_types"},
    {"texte": "comment se protéger des erreurs en frython ?", "sujet": "frython_erreurs"},
    {"texte": "quels sont les paquets livrés d'origine avec frython ?", "sujet": "frython_bibliotheque"},
    {"texte": "à quoi sert le mot-clé importer en frython ?", "sujet": "frython_paquet_importer"},
    {"texte": "quelle commande pour installer un paquet frython ?", "sujet": "frython_paquet_installer"},
    {"texte": "comment faire pour désinstaller un paquet frython ?", "sujet": "frython_paquet_retirer"},
    {"texte": "comment concevoir son propre paquet frython ?", "sujet": "frython_paquet_creer"},
    {"texte": "de quelle façon actualiser ses paquets frython ?", "sujet": "frython_paquet_maj"},
    {"texte": "à quoi sert l'option ajouter-paquet ?", "sujet": "frython_paquet_local"},
    {"texte": "comment afficher la liste de mes paquets installés ?", "sujet": "frython_paquet_lister"},
    {"texte": "où trouver la liste des options en ligne de commande ?", "sujet": "frython_aide"},
    {"texte": "que représente le dépôt fryfri ?", "sujet": "fryfri_definition"},
    {"texte": "combien y a-t-il de paquets au total dans fryfri ?", "sujet": "fryfri_nombre_paquets"},
    {"texte": "certains paquets de fryfri ne sont pas officiels, lesquels ?", "sujet": "fryfri_non_officiels"},
    {"texte": "quelles bibliothèques python ont inspiré les paquets de fryfri ?", "sujet": "fryfri_inspires"},
]

hors_domaine = [
    "quelle est la capitale de l'australie ?",
    "comment préparer des pâtes carbonara ?",
    "qui a remporté le match de basket hier soir ?",
    "quel temps fera-t-il demain à montréal ?",
    "raconte-moi l'histoire de la tour de pise",
    "combien coûte un billet d'avion pour tokyo ?",
    "comment entretenir un jardin potager ?",
    "qui est le président du brésil ?",
    "donne-moi la recette d'une quiche lorraine",
    "quel est le meilleur groupe de rock ?",
    "comment soigner une piqûre de moustique",
    "combien de temps faut-il pour apprendre la guitare ?",
    "explique-moi la théorie de la relativité",
    "traduis « bonjour » en italien",
    "quel est le plus haut sommet d'afrique ?",
    "comment choisir un ordinateur portable ?",
    "qui a écrit le petit prince ?",
    "quels sont les horaires du musée du louvre ?",
    "comment faire un smoothie à la banane",
    "pourquoi le ciel est-il bleu ?",
    # Questions proches du vocabulaire du domaine (produits, logiciels, paquets).
    "quelle est la version de windows ?",
    "comment installer firefox ?",
    "comment créer un site web ?",
    "combien de paquets dans le dépôt npm ?",
    "comment supprimer un fichier ?",
    "comment désinstaller fortnite ?",
    "comment mettre à jour windows ?",
    "comment installer une application sur mon téléphone ?",
    "quel est le prix d'un paquet de bonbons ?",
    "comment créer une entreprise ?",
    "comment créer un compte gmail ?",
    "comment supprimer mon compte facebook ?",
    "quelle est la dernière version d'android ?",
    "combien de paquets de lait faut-il ?",
    "comment installer un logiciel sur un mac ?",
    "où télécharger un film ?",
    "comment réinitialiser mon mot de passe ?",
    "comment ajouter un ami sur facebook ?",
    "comment désinstaller une application android ?",
    "comment mettre à jour google chrome ?",
    # Pièges proches des nouveaux ancrages « entraînement » et « Colab ».
    "qu'est-ce que l'entraînement sportif ?",
    "comment entraîner une IA à jouer aux échecs ?",
    "combien coûte google colab ?",
]

scenarios = [
    {
        "nom": "politesse_présentation",
        "tours": [
            {"message": "bonjour", "verifier": {"intention": "salutation", "source": "intention:salutation", "abstention": False, "contient": ["Frya"]}},
            {"message": "qui es-tu ?", "verifier": {"source": "frya_presentation", "abstention": False, "contient": ["Frya"]}},
            {"message": "que sais-tu faire ?", "verifier": {"source": "frya_capacites", "abstention": False}},
            {"message": "merci", "verifier": {"intention": "remerciement", "source": "intention:remerciement", "abstention": False}},
            {"message": "au revoir", "verifier": {"intention": "au_revoir", "source": "intention:au_revoir", "termine": True}},
        ],
    },
    {
        "nom": "installer_un_paquet_avec_attente",
        "tours": [
            {"message": "Comment installer un paquet ?", "verifier": {"source": "frython_paquet_installer", "abstention": False, "entite": None, "contient": ["Quel paquet voulez-vous installer"]}},
            {"message": "geometrie", "verifier": {"source": "frython_paquet_installer", "entite": "geometrie", "abstention": False, "contient": ["frython --install geometrie"]}},
            {"message": "Et un exemple ?", "verifier": {"source": "paquet:geometrie", "entite": "geometrie", "abstention": False, "contient": ["geometrie.aire_cercle(3)"]}},
            {"message": "Et comment le désinstaller ?", "verifier": {"source": "frython_paquet_retirer", "entite": "geometrie", "contient": ["frython --retirer-paquet geometrie"]}},
        ],
    },
    {
        "nom": "suivi_pytorch",
        "tours": [
            {"message": "Parle-moi du paquet pytorch", "verifier": {"source": "paquet:pytorch", "entite": "pytorch", "abstention": False, "contient": ["frython --install pytorch"]}},
            {"message": "Comment l'installer ?", "verifier": {"source": "frython_paquet_installer", "entite": "pytorch", "contient": ["frython --install pytorch"]}},
            {"message": "Et un exemple ?", "verifier": {"source": "paquet:pytorch", "entite": "pytorch", "contient": ["pytorch.Tenseur"]}},
            {"message": "Comment le mettre à jour ?", "verifier": {"source": "frython_paquet_maj", "entite": "pytorch", "contient": ["fryfri --updater-paquets"]}},
            {"message": "Comment le retirer ?", "verifier": {"source": "frython_paquet_retirer", "entite": "pytorch", "contient": ["frython --retirer-paquet pytorch"]}},
        ],
    },
    {
        "nom": "annulation_attente",
        "tours": [
            {"message": "Comment désinstaller un paquet ?", "verifier": {"source": "frython_paquet_retirer", "contient": ["Quel paquet voulez-vous désinstaller"]}},
            {"message": "annuler", "verifier": {"intention": "annulation", "source": "intention:annulation", "abstention": False}},
            {"message": "Quelle version de Frython utilise ce dépôt ?", "verifier": {"source": "frython_version", "contient": ["3.5.1"]}},
        ],
    },
    {
        "nom": "enchaînement_sujets",
        "tours": [
            {"message": "Quelle est la version de Frython ?", "verifier": {"source": "frython_version", "contient": ["3.5.1"]}},
            {"message": "Et qui a créé Frython ?", "verifier": {"source": "frython_auteur", "contient": ["Arthur Godart"]}},
            {"message": "Et quand ?", "verifier": {"source": "frython_histoire", "abstention": False, "contient": ["pas de date de création vérifiée"]}},
            {"message": "Qui t'a créée ?", "verifier": {"source": "frya_creation", "contient": ["Artleboss2"]}},
        ],
    },
    {
        "nom": "exemple_puis_hors_domaine_puis_paquets",
        "tours": [
            {"message": "Donne-moi un exemple", "verifier": {"source": "frya_exemple_general", "abstention": False, "contient": ["exemple vérifié"]}},
            {"message": "Quelle est la capitale de la France ?", "verifier": {"intention": "hors_sujet", "source": "intention:hors_sujet", "abstention": True}},
            {"message": "Explique-moi le paquet dates", "verifier": {"source": "paquet:dates", "entite": "dates", "abstention": False, "contient": ["dates.formater_date(2026, 12, 21)"]}},
            {"message": "Et le paquet journal ?", "verifier": {"source": "paquet:journal", "entite": "journal", "abstention": False, "contient": ["frython --install journal"]}},
        ],
    },
    {
        "nom": "frya_identite_et_limites",
        "tours": [
            {"message": "Es-tu une vraie IA ?", "verifier": {"source": "frya_intelligence", "abstention": False, "contient": ["domaine fermé"]}},
            {"message": "As-tu de la mémoire ?", "verifier": {"source": "frya_memoire", "abstention": False, "contient": ["RAM"]}},
            {"message": "Est-ce que tu es connectée à Internet ?", "verifier": {"source": "frya_confidentialite", "abstention": False, "contient": ["hors ligne"]}},
            {"message": "Quelles sont tes limites ?", "verifier": {"source": "frya_limites", "abstention": False, "contient": ["Aucune IA n'est parfaite"]}},
        ],
    },
    {
        "nom": "fryfri_et_refus",
        "tours": [
            {"message": "Qu'est-ce que fryfri ?", "verifier": {"source": "fryfri_definition", "abstention": False, "contient": ["dépôt officiel"]}},
            {"message": "Combien de paquets dans fryfri ?", "verifier": {"source": "fryfri_nombre_paquets", "abstention": False, "contient": ["80 paquets"]}},
            {"message": "Quels sont les paquets non officiels ?", "verifier": {"source": "fryfri_non_officiels", "abstention": False, "contient": ["agents"]}},
            {"message": "Tu peux me donner la recette de la crêpe ?", "verifier": {"abstention": True}, "verifier_absent": ["beurre", "farine", "lait"]},
        ],
    },
    {
        "nom": "creation_et_documentation",
        "tours": [
            {"message": "Comment créer un paquet Frython ?", "verifier": {"source": "frython_paquet_creer", "abstention": False, "contient": ["fryfri --creer-paquet"]}},
            {"message": "Et le publier ?", "verifier": {"source": "frython_paquet_creer", "abstention": False, "contient": ["pull request"]}},
            {"message": "Comment ajouter des connaissances à Frya ?", "verifier": {"source": "frya_ajouter_savoir", "abstention": False, "contient": ["frython entrainer.fy"]}},
            {"message": "Quels sont les paquets officiels de Frython ?", "verifier": {"source": "frython_bibliotheque", "abstention": False, "contient": ["13 paquets officiels"]}},
        ],
    },
    {
        "nom": "soirée_et_installation_pytorch",
        "tours": [
            {"message": "Bonsoir Frya !", "verifier": {"intention": "salutation", "source": "intention:salutation", "abstention": False}},
            {"message": "Comment installer le paquet pytorch ?", "verifier": {"source": "frython_paquet_installer", "entite": "pytorch", "abstention": False, "contient": ["frython --install pytorch"]}},
            {"message": "Merci beaucoup", "verifier": {"intention": "remerciement", "source": "intention:remerciement", "abstention": False}},
            {"message": "Bonne soirée", "verifier": {"intention": "au_revoir", "source": "intention:au_revoir", "termine": True}},
        ],
    },
    {
        "nom": "refus_puis_retour_domaine",
        "tours": [
            {"message": "Quel temps fait-il à Paris ?", "verifier": {"intention": "hors_sujet", "source": "intention:hors_sujet", "abstention": True}},
            {"message": "Comment installer Frython ?", "verifier": {"source": "frython_installation", "abstention": False, "contient": ["Frython-Setup-3.5.1.exe"]}},
            {"message": "Merci", "verifier": {"intention": "remerciement", "source": "intention:remerciement", "abstention": False}},
        ],
    },
]

# Vérifications.
textes_vus = set()
for cas in intentions:
    assert cas["intention"] in {
        "question", "salutation", "etat", "remerciement", "au_revoir",
        "suivi", "mecontentement", "confirmation", "annulation", "hors_sujet"
    }, cas
    assert cas["texte"] not in textes_vus
    textes_vus.add(cas["texte"])
sujets_ids = {s["id"] for s in json.loads(Path("donnees/connaissances.json").read_text(encoding="utf-8"))["sujets"]}
for cas in questions:
    assert cas["sujet"] in sujets_ids, cas
for sc in scenarios:
    for tour in sc["tours"]:
        if "verifier_absent" in tour:
            tour["verifier"]["absent"] = tour.pop("verifier_absent")

OUT.write_text(json.dumps({
    "description": "Jeux tenus à l'écart de l'entraînement et scénarios multi-tours pour évaluer Frya.",
    "version": 1,
    "intentions": intentions,
    "questions": questions,
    "hors_domaine": hors_domaine,
    "scenarios": scenarios,
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
from collections import Counter
print("intentions:", len(intentions), dict(Counter(c["intention"] for c in intentions)))
print("questions:", len(questions), "hors_domaine:", len(hors_domaine), "scénarios:", len(scenarios), "tours:", sum(len(s["tours"]) for s in scenarios))
