# -*- coding: utf-8 -*-
"""Génère donnees/intentions.json (phrases d'entraînement par intention).

Usage : python outils/generer_intentions.py [SORTIE]
Fusionne la liste de base et outils/extra_intentions.json.
"""
import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("donnees/intentions.json")

intentions = {
    "question": [
        # Frython : définition, version, auteur, histoire
        "qu'est-ce que frython", "c'est quoi frython exactement", "explique-moi frython",
        "frython c'est quel genre de langage", "présente-moi le langage frython",
        "frython est un langage de programmation ?", "en quoi consiste frython",
        "à quoi sert frython", "donne-moi une définition de frython",
        "quelle version de frython est installée", "comment connaître la version de frython",
        "frython 3.5.1 c'est la dernière version ?", "numéro de version de frython",
        "quelle est la version actuelle du langage frython", "comment voir la version installée de frython",
        "qui a développé frython", "c'est qui le créateur de frython", "auteur de frython",
        "qui est derrière frython", "qui a mis au point frython", "par qui frython a-t-il été créé",
        "quand est sorti frython", "date de création de frython", "histoire du langage frython",
        "depuis combien de temps frython existe", "quelles sont les dates de sortie des versions de frython",
        # Installation
        "comment télécharger et installer frython", "où je peux trouver frython à télécharger",
        "installer frython sous windows", "lien de téléchargement de frython",
        "comment mettre frython sur mon pc", "comment se procurer frython",
        "où télécharger l'exécutable frython", "frython installation windows",
        "à quoi sert l'installateur frython", "que fait frython setup",
        "frython setup 3.5.1 installe quoi", "qu'est-ce que l'installateur windows installe",
        "quels sont les fichiers de la release frython", "à quoi sert sha256sums txt",
        "contenu de la dernière release frython", "quels fichiers sont téléchargeables avec frython",
        "adresse du site frython", "ou est la documentation officielle de frython",
        "lien vers la doc frython", "sur quel site aller pour frython", "où trouver la documentation de frython",
        # Différences avec Python
        "frython a besoin de python ?", "différence entre frython et python",
        "est-ce que frython remplace python", "frython fonctionne sans python ?",
        "est-ce que python est obligatoire pour frython", "frython est-il un python français",
        "quelles différences entre frython et le langage python", "est-ce que frython utilise l'interpréteur python",
        # Syntaxe et base du langage
        "comment lancer un programme frython", "comment exécuter un fichier fy",
        "comment démarrer un script frython", "comment faire tourner du code frython",
        "comment exécuter du code frython en ligne de commande", "comment lancer frython avec un fichier",
        "comment faire une boucle for en frython", "comment définir une classe en frython",
        "syntaxe d'une fonction frython", "quels mots-clés utiliser en frython",
        "comment écrire un si en frython", "comment faire une boucle tant que en frython",
        "comment déclarer une variable en frython", "comment écrire une condition en frython",
        "comment afficher bonjour à l'écran en frython", "comment print en frython",
        "comment montrer une variable en frython", "comment afficher du texte avec frython",
        "quels types de valeurs en frython", "comment transformer un entier en chaîne frython",
        "liste des types frython", "c'est quoi un booléen en frython",
        "comment convertir un décimal en entier frython", "quels sont les types primitifs en frython",
        "comment attraper une erreur frython", "utiliser essayer sauf en frython",
        "comment lever une exception en frython", "gestion des erreurs frython",
        "comment gérer une erreur de valeur en frython", "comment afficher un message d'erreur en frython",
        # Aide et commandes
        "comment avoir l'aide de frython", "liste des commandes frython",
        "quelles options pour frython", "aide en ligne de commande frython",
        "quelles sont les commandes disponibles avec frython", "comment afficher les mots-clés de frython",
        # Bibliothèque et paquets
        "quels paquets officiels sont fournis avec frython", "liste des paquets de la bibliothèque frython",
        "combien de paquets officiels frython", "paquets inclus dans frython",
        "quels sont les 13 paquets officiels", "où sont rangés les paquets officiels de frython",
        "comment importer geometrie en frython", "comment on utilise un paquet frython",
        "syntaxe importer frython", "où frython cherche les paquets",
        "comment importer un module frython", "comment appeler une fonction d'un paquet frython",
        "comment installer un paquet avec frython", "installer geometrie depuis fryfri",
        "commande pour ajouter un paquet frython", "comment installer plusieurs paquets frython",
        "installer un paquet frython depuis le dépôt", "comment télécharger un paquet du dépôt fryfri",
        "comment supprimer un paquet frython installé", "désinstaller geometrie frython",
        "comment enlever un paquet installé", "frython retirer paquet commande",
        "comment créer mon paquet frython", "comment construire un paquet pour fryfri",
        "créer un paquet autonome frython", "comment proposer un paquet dans fryfri",
        "comment publier mon paquet frython", "comment mettre à jour mes paquets frython",
        "comment actualiser fryfri", "commande pour mettre à jour frython",
        "comment mettre à jour frython.exe", "comment mettre à jour un paquet installé",
        "comment ajouter un paquet depuis mon disque", "installer un paquet local frython",
        "ajouter un dossier de paquet frython", "comment utiliser ajouter paquet",
        "comment voir la liste des paquets installés", "commande pour lister les paquets frython",
        "quels paquets sont disponibles dans fryfri", "comment afficher mes paquets",
        "comment vérifier que le paquet est installé", "où sont installés les paquets frython",
        # fryfri
        "c'est quoi le dépôt fryfri", "explique-moi fryfri", "fryfri sert à quoi",
        "fryfri c'est quoi comme dépôt", "fryfri est le pypi de frython ?",
        "comment fonctionne le dépôt de paquets fryfri", "qui gère fryfri",
        "combien de paquets il y a dans fryfri", "nombre total de paquets fryfri",
        "il y a combien de paquets dans le dépôt", "combien de paquets propose fryfri",
        "quels paquets de fryfri sont non officiels", "les paquets non officiels de fryfri",
        "quels sont les paquets non officiels", "quels paquets sont marqués non officiels",
        "quels paquets fryfri sont inspirés de python", "paquets traduits de bibliothèques python",
        "fryfri contient quels équivalents de bibliothèques python", "quelles bibliothèques python ont été réécrites en frython",
        "combien de paquets fryfri sont inspirés de python",
        # Package-specific (entity path)
        "c'est quoi le paquet geometrie", "que contient pytorch", "à quoi sert transformers",
        "comment fonctionne scikit learn dans frython", "explique le paquet agents",
        "que fait le paquet langgraph", "comment utiliser donnees json", "à quoi sert le paquet dates",
        "présente le paquet apprentissage", "que peut faire le paquet pytorch",
        # Frya
        "qui es-tu exactement", "que sais-tu faire frya", "comment tu fonctionnes",
        "quelles sont tes limites", "est-ce que tu peux te tromper", "sur quoi tu peux répondre",
        "est-ce que tu es chatgpt", "es-tu connectée à internet", "comment t'entraîner",
        "comment évaluer frya", "comment lancer la discussion avec frya",
        "comment ajouter des connaissances à frya", "où sont stockées tes connaissances",
        "quels paquets composent frython-ai", "comment utiliser frya dans mon code",
        "pourquoi une petite ia locale", "pourquoi pas colab", "pourquoi ne pas utiliser google colab",
        "quelle est ta version", "qui t'a créée", "pourquoi tu t'appelles frya",
        "as-tu de la mémoire", "est-ce que frya marche hors ligne",
        "donne-moi un exemple d'utilisation d'un paquet", "un exemple d'utilisation",
        "quels sont les sujets que tu connais", "que fais-tu comme travail",
        "comment es-tu entraînée", "où est ton modèle", "est-ce que tu retiens la conversation",
        "est-ce que mes messages sont envoyés sur internet", "comment fonctionne ta mémoire",
        "comment tu fais pour comprendre une question", "est-ce que tu hallucines",
        "comment ajouter un sujet dans ta base", "quels sont tes scores", "comment savoir si tu es fiable",
        "comment discuter avec toi", "quelle commande pour te lancer", "comment te parler",
        "que veut dire frya", "qui a créé frya", "qu'est-ce que le projet frython-ai",
        "comment est organisé le projet frython-ai", "quels fichiers contient frython-ai",
        "à quoi sert le paquet frya", "comment programmer avec frya",
    ],
    "salutation": [
        "bonjour", "salut", "bonsoir", "coucou", "hello", "bonjour frya", "salut frya",
        "bonsoir frya", "coucou frya", "hello frya", "bonjour à toi", "salut à toi",
        "bonsoir à toi", "hey", "bonjour tout le monde", "salut tout le monde",
        "bjr", "cc", "bonjour !", "salut !", "bonsoir !", "coucou !",
        "yo", "plop", "bonjour madame", "salutations", "bonjour, ça va ?",
        "salut, comment ça va ?", "bonsoir frya, tu vas bien ?", "bonjour bonjour",
    ],
    "etat": [
        "comment vas-tu ?", "comment tu vas ?", "ça va ?", "tu vas bien ?",
        "comment ça va ?", "comment allez-vous ?", "tu es en forme ?",
        "quoi de neuf ?", "comment se passe ta journée ?", "tu te portes bien ?",
        "ça roule ?", "tu vas bien frya ?", "comment va frya ?", "ça va bien ?",
        "tu es prête ?", "tu es là ?", "comment tu te sens ?", "la forme ?",
        "tout va bien ?", "comment va la vie ?", "tu passes une bonne journée ?",
    ],
    "remerciement": [
        "merci", "merci beaucoup", "merci bien", "merci frya", "je te remercie",
        "je vous remercie", "merci pour ton aide", "merci pour votre aide",
        "merci pour la réponse", "merci pour l'information", "merci pour l'explication",
        "c'est très clair merci", "parfait merci", "super merci", "mrc",
        "merci infiniment", "mille mercis", "grâce à toi j'ai compris merci",
        "merci à toi", "merci à vous", "merci c'est gentil", "merci pour tout",
        "top merci", "nickel merci bien", "je te dis merci", "merci d'avoir répondu",
        "merci pour ces précisions", "ça m'a bien aidé merci",
    ],
    "au_revoir": [
        "au revoir", "à bientôt", "à plus", "à plus tard", "bye", "bye bye",
        "bonne journée", "bonne soirée", "bonne nuit", "à la prochaine", "ciao",
        "je m'en vais", "je te laisse", "je vous laisse", "au revoir frya",
        "salut au revoir", "au revoir et merci", "merci au revoir", "à bientôt frya",
        "bonne continuation", "porte-toi bien", "au plaisir", "à demain",
        "à tout à l'heure", "exit", "quitter", "quit",
    ],
    "suivi": [
        "et pour l'installer ?", "et le désinstaller ?", "et comment le désinstaller ?",
        "comment l'installer ?", "comment l'utiliser ?", "et un exemple ?",
        "un exemple ?", "montre-moi", "montre un exemple", "encore", "et ensuite ?",
        "et après ?", "et lui ?", "et ça ?", "et pour frython ?",
        "et quel est son nom ?", "et qui l'a créé ?", "et quand ?", "pourquoi ?",
        "comment ça ?", "tu peux préciser ?", "donne plus de détails", "continue",
        "et la documentation ?", "et les autres paquets ?", "lequel ?",
        "lequel tu recommandes ?", "et pour le créer ?", "et sa version ?",
        "c'est où ?", "combien ?", "et combien de paquets ?",
        "et si je veux l'installer ?", "pareil pour les autres ?",
        "et pour le retirer ?", "et un exemple avec dates ?", "et pour pytorch ?",
        "qu'est-ce que tu veux dire ?",
        "peux-tu développer ?", "et la suite ?", "et pour le mettre à jour ?",
        "et sa réponse ?", "et le tien ?", "et le paquet ?", "et pour la version ?",
        "et l'aide ?", "tu peux en dire plus ?", "et le créer ?", "et le publier ?",
        "et pour la lancer ?", "et son auteur ?", "et l'installer sur windows ?",
        "et pour l'installer aussi ?", "comment on fait ?", "et alors ?",
    ],
    "mecontentement": [
        "tu te trompes", "c'est faux", "c'est nul", "ça ne marche pas",
        "ta réponse est mauvaise", "je ne suis pas content", "je ne suis pas contente",
        "ce n'est pas ça", "ce n'est pas ce que j'ai demandé", "tu ne comprends rien",
        "nul", "incroyable ça ne fonctionne pas", "ta réponse est fausse",
        "tu as tort", "c'est inutile", "je suis déçu", "je suis déçue",
        "ça ne répond pas à ma question", "tu racontes n'importe quoi",
        "c'est vraiment mauvais", "pas utile", "tu ne m'aides pas",
        "c'est erroné", "ta réponse ne correspond pas", "je ne suis pas satisfait",
    ],
    "confirmation": [
        "oui", "oui merci", "d'accord", "ok", "ok merci", "très bien",
        "c'est ça", "exactement", "volontiers", "bien sûr", "tout à fait",
        "oui c'est exact", "parfait", "oui je veux", "effectivement", "oui oui",
        "carrément", "oui s'il te plaît", "oui s'il vous plaît", "ok ça marche",
        "d'accord pour ça", "oui bien sûr", "oui volontiers", "tout à fait d'accord",
        "c'est exact", "oui c'est bien ça",
    ],
    "annulation": [
        "non", "non merci", "pas maintenant", "annule", "annuler",
        "laisse tomber", "pas du tout", "arrête", "stop", "non merci pas besoin",
        "je ne veux pas", "pas question", "oublie", "oublions", "pas pour l'instant",
        "plus tard", "non pas ça", "ça suffit", "abandonne", "on arrête là",
        "non finalement", "non laisse", "non rien",
    ],
    "hors_sujet": [
        "quelle est la capitale de la france", "qui a gagné le match hier",
        "donne-moi la météo de demain", "comment faire une tarte aux pommes",
        "quel est le prix du bitcoin", "raconte-moi une blague",
        "qui est le président des états-unis", "combien font 2 plus 2",
        "traduis bonjour en anglais", "écris-moi un poème", "quel temps fait-il à paris",
        "comment soigner un rhume", "quelle est la recette de la crêpe",
        "donne-moi le score du psg", "qui a écrit les misérables",
        "quelle est la monnaie du japon", "comment apprendre le piano",
        "quel est le plus grand pays du monde", "recommande-moi un film",
        "comment faire du café", "qui est napoléon", "quelle heure est-il à new york",
        "combien de jours dans une année", "explique-moi la guerre froide",
        "donne-moi une citation motivante", "comment perdre du poids",
        "quel est le sens de la vie", "raconte-moi l'histoire de rome",
        "comment jouer aux échecs", "quelle est la vitesse de la lumière",
        "écris un email à mon patron", "résume le livre harry potter",
        "qui a peint la joconde", "comment calculer une intégrale",
        "quel est le meilleur téléphone", "traduis cette phrase en espagnol",
        "donne-moi un conseil de cuisine", "quelles sont les prochaines vacances scolaires",
        "combien de pays en europe", "quel est le climat en australie",
        "comment faire un gâteau au chocolat", "qui a gagné la coupe du monde",
        "quel est le meilleur restaurant de la ville", "comment dormir mieux",
        "combien coûte une voiture électrique", "comment apprendre l'espagnol",
        "quel animal est le plus rapide", "où se trouve le mont everest",
        "comment fabriquer du savon", "quel est le film le plus long",
        "joue-moi de la musique", "quel est ton film préféré",
        "qu'est-ce que tu penses de la politique", "donne-moi les résultats des élections",
        "comment voyager pas cher", "raconte-moi une histoire drôle",
        "comment devenir célèbre", "quel est le meilleur sport pour la santé",
    ],
}

import json as _json
from pathlib import Path as _Path
_extra = _json.loads((_Path(__file__).parent / "extra_intentions.json").read_text(encoding="utf-8"))
for _intention, _phrases in _extra.items():
    for _phrase in _phrases:
        if _phrase not in intentions[_intention]:
            intentions[_intention].append(_phrase)

# Vérifications simples.
vus = {}
total = 0
for intention, phrases in intentions.items():
    assert len(phrases) == len(set(phrases)), intention
    for phrase in phrases:
        cle = phrase.lower()
        assert cle not in vus, (phrase, intention, vus.get(cle))
        vus[cle] = intention
        total += 1

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps({
    "description": "Phrases d'entraînement du classifieur d'intentions de Frya (domaine fermé Frython / fryfri / frython-ai).",
    "version": 1,
    "intentions": intentions,
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
for intention in sorted(intentions):
    print(f"{intention:15s} {len(intentions[intention]):3d}")
print("total", total)
