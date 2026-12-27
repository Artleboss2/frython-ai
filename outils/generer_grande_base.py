# -*- coding: utf-8 -*-
"""Construit la grande base de données de frython-ai à partir des sources vérifiées.

Usage (depuis la racine du dépôt) :
    python outils/collecter_sources.py        # télécharge frython + fryfri dans sources/
    python outils/generer_grande_base.py
    python outils/generer_grande_base.py --frython sources/frython --fryfri sources/fryfri

Ce que le script fabrique :
  1. donnees/grande_base.json — base d'entraînement :
       - passages : documentation Frython, README, llms.txt/llms-full, exemples,
         paquets officiels, README des 80 paquets fryfri, sujets vérifiés de Frya ;
       - questions synthétiques par passage (pour l'entraînement) ;
       - intentions augmentées (10 intentions, plusieurs milliers de phrases) ;
  2. donnees/base_documentaire.json — base documentaire vérifiée lue par Frya :
       - passages de la documentation officielle Frython (titre, texte, mots-clés, questions).

Tout le texte vient des dépôts officiels Artleboss2/frython, Artleboss2/fryfri
et des données vérifiées de frython-ai. Aucune phrase de donnees/evaluation.json
n'est recopiée dans l'entraînement (contrôle en fin de script).
"""
import argparse
import json
import math
import random
import re
import sys
from collections import Counter
from pathlib import Path

from texte_fr import MOTS_VIDES, mots_cles, normaliser, sans_accents_unicode, racine

RACINE = Path(__file__).resolve().parent.parent
DATE_MAJ = "2026-12-26"
ARRET = set(MOTS_VIDES)
random.seed(20261226)

TITRES_IGNORES = (
    "sommaire", "table des matières", "contribuer", "licence", "marque",
    "sponsors", "discussions", "remerciements", "sommaire"
)
TITRES_SANS_NUMERO = re.compile(r"^[\d.)\s]+")


def lire(chemin):
    return Path(chemin).read_text(encoding="utf-8", errors="replace")


def nettoyer_markdown(texte):
    """Enlève badges, images, liens et lignes de séparation inutiles."""
    t = texte.replace("\r\n", "\n").replace("\r", "\n")
    t = re.sub(r"!\[[^\]\n]*\]\([^)\n]*\)", "", t)
    t = re.sub(r"\[([^\]\n]+)\]\([^)\n]+\)", r"\1", t)
    t = re.sub(r"</?[a-zA-Z][a-zA-Z0-9-]*(?:\s[^<>\n]*)?/?>", "", t)
    lignes = []
    for ligne in t.split("\n"):
        if ligne.strip() in ("---", "***", "___"):
            lignes.append("")
        else:
            lignes.append(ligne.rstrip())
    t = "\n".join(lignes)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def titres_lisibles(titre):
    t = TITRES_SANS_NUMERO.sub("", titre).strip()
    t = re.sub(r"[*_`]", "", t).strip()
    t = re.sub(r"^[^0-9A-Za-zÀ-ÖØ-öø-ÿ]+", "", t).strip()
    return t


def decouper_sections(markdown, niveau_max=3):
    """Découpe un markdown en sections (titre, corps) hors blocs de code."""
    sections = []
    pile = []
    corps = []
    dans_code = False

    def enregistrer():
        if not pile:
            return
        titre = " > ".join(t for _, t in pile)
        texte = "\n".join(corps).strip()
        sections.append((titre, texte))

    for ligne in markdown.split("\n"):
        if ligne.strip().startswith("```"):
            dans_code = not dans_code
            corps.append(ligne)
            continue
        if dans_code == False:
            m = re.match(r"^(#{1,4})\s+(.+?)\s*#*\s*$", ligne)
            if m:
                niveau = len(m.group(1))
                if niveau == 1:
                    enregistrer()
                    corps = []
                    pile = []
                    continue
                if niveau <= niveau_max:
                    enregistrer()
                    corps = []
                    while pile and pile[-1][0] >= niveau:
                        pile.pop()
                    pile.append((niveau, titres_lisibles(m.group(2))))
                    continue
        corps.append(ligne)
    enregistrer()
    return sections


def decouper_blocs(texte, max_car=950):
    """Découpe un corps de section en blocs de taille raisonnable."""
    blocs = []
    courant = []
    dans_code = False

    def pousser():
        contenu = "\n".join(courant).strip()
        if contenu:
            blocs.append(contenu)

    for ligne in texte.split("\n"):
        if ligne.strip().startswith("```"):
            dans_code = not dans_code
        if ligne.strip() == "" and dans_code == False:
            pousser()
            courant = []
        else:
            courant.append(ligne)
    if dans_code:
        courant.append("")
    pousser()

    # Fusionne les blocs trop petits, garde les blocs de code entiers.
    morceaux = []
    tampon = ""
    for bloc in blocs:
        if len(bloc) > max_car * 2:
            if tampon:
                morceaux.append(tampon)
                tampon = ""
            if "```" in bloc:
                morceaux.append(bloc)
                continue
            # Grand tableau ou grande liste : coupe par lignes.
            bout = ""
            for ligne in bloc.split("\n"):
                if len(bout) + len(ligne) + 1 <= max_car:
                    bout = (bout + "\n" + ligne).strip("\n")
                else:
                    if bout:
                        morceaux.append(bout)
                    bout = ligne
            if bout:
                morceaux.append(bout)
            continue
        if len(tampon) + len(bloc) + 2 <= max_car:
            tampon = (tampon + "\n\n" + bloc).strip()
        elif len(bloc) <= max_car:
            if tampon:
                morceaux.append(tampon)
            tampon = bloc
        else:
            if tampon:
                morceaux.append(tampon)
                tampon = ""
            # Un paragraphe trop long : coupe sur les fins de phrase.
            phrases = re.split(r"(?<=[.!?])\s+", bloc)
            bout = ""
            for phrase in phrases:
                if len(bout) + len(phrase) + 1 <= max_car:
                    bout = (bout + " " + phrase).strip()
                else:
                    if bout:
                        morceaux.append(bout)
                    bout = phrase
            if bout:
                morceaux.append(bout)
    if tampon:
        morceaux.append(tampon)
    return [m for m in morceaux if len(m.strip()) >= 40]


def signature_mots(texte, n=6):
    """Ensemble de n-grammes de mots pour repérer les doublons proches."""
    mots = normaliser(texte).split()
    if len(mots) < n:
        return {" ".join(mots)}
    return {" ".join(mots[i:i + n]) for i in range(0, len(mots) - n + 1)}


def est_doublon(texte, signatures, seuil=0.55):
    sig = signature_mots(texte)
    if not sig:
        return True
    for autre in signatures:
        if len(sig) == 0 or len(autre) == 0:
            continue
        communs = len(sig & autre)
        if communs / float(min(len(sig), len(autre))) >= seuil:
            return True
    return False


def extraire_faq(markdown, source):
    """Extrait les paires **Question ?** / réponse d'un markdown."""
    faq = []
    lignes = markdown.replace("\r\n", "\n").split("\n")
    i = 0
    while i < len(lignes):
        m = re.match(r"^\*\*(.+?\?)\*\*\s*$", lignes[i].strip())
        if m:
            question = m.group(1).strip()
            i += 1
            reponse = []
            while i < len(lignes):
                suivant = lignes[i].strip()
                if re.match(r"^\*\*(.+?\?)\*\*\s*$", suivant) or suivant.startswith("#") or suivant == "---":
                    break
                if suivant:
                    reponse.append(suivant)
                i += 1
            texte = nettoyer_markdown("\n".join(reponse))
            if len(texte) >= 30:
                faq.append({"question": question, "reponse": texte, "source": source})
            continue
        i += 1
    return faq


def extraire_mots_cles(texte, titre, maximum=14):
    comptes = Counter()
    for m in mots_cles(titre):
        comptes[m] += 4
    for m in mots_cles(texte):
        if len(m) >= 3:
            comptes[m] += 1
    return [m for m, _ in comptes.most_common(maximum)]


def en_minuscule(texte):
    if not texte:
        return texte
    return texte[0].lower() + texte[1:]


def questions_pour_passage(titre, mots):
    """Questions synthétiques (entraînement) tirées du titre et des mots-clés."""
    t = en_minuscule(titres_lisibles(titre))
    if not t:
        return []
    questions = []
    if t.endswith("?"):
        questions.append(t)
        questions.append("%s (réponse en frython)" % t[:-1].strip())
        return questions[:2]
    debut = t.split()[0] if t.split() else ""
    infinitifs = ("installer", "utiliser", "créer", "gérer", "ajouter", "retirer", "lancer",
                  "exécuter", "écrire", "lire", "tester", "publier", "mettre", "importer",
                  "configurer", "comprendre", "apprendre", "découvrir", "contribuer", "demander")
    if debut in infinitifs:
        questions.append("comment %s ?" % t)
        questions.append("comment faire pour %s en frython ?" % t)
    else:
        questions.append("qu'est-ce que %s en frython ?" % t)
        questions.append("comment utiliser %s en frython ?" % t)
        questions.append("parle-moi de %s en frython" % t)
    dans_titre = set(mots_cles(t))
    ajoutes = 0
    for mot in mots:
        if ajoutes >= 3:
            break
        if len(mot) >= 4 and mot not in dans_titre and mot not in [normaliser(q) for q in questions]:
            questions.append("que sais-tu sur %s en frython ?" % mot)
            ajoutes += 1
    vus = set()
    resultat = []
    for q in questions:
        cle = normaliser(q)
        if cle and cle not in vus:
            vus.add(cle)
            resultat.append(q)
    return resultat[:6]


def affiner_mots_cles(base_doc, maximum=14):
    """Classe les mots-clés des passages par tf × idf (mots propres au passage)."""
    df = Counter()
    for passage in base_doc:
        for mot in set(mots_cles(passage["texte"])):
            df[mot] += 1
    total = len(base_doc)
    for passage in base_doc:
        titres = set(mots_cles(passage["titre"]))
        comptes = Counter(m for m in mots_cles(passage["texte"]) if len(m) >= 3)
        scores = {}
        for mot, compte in comptes.items():
            idf = math.log((1.0 + total) / (1.0 + df[mot])) + 1.0
            scores[mot] = compte * idf * (3.0 if mot in titres else 1.0)
        for mot in titres:
            scores[mot] = scores.get(mot, 0.0) + 20.0
        classes = sorted(scores.items(), key=lambda paire: (-paire[1], paire[0]))
        passage["mots_cles"] = [mot for mot, _ in classes[:maximum]]


def ajouter_passage(passages, signatures, source, titre, texte, usage, questions=None):
    if not texte or len(texte.strip()) < 40:
        return
    if est_doublon(texte, signatures):
        return
    signatures.append(signature_mots(texte))
    identifiant = "%s-%03d" % (re.sub(r"[^a-z0-9]+", "_", source.lower()).strip("_")[:24], len(passages) + 1)
    mots = extraire_mots_cles(texte, titre)
    passage = {
        "id": identifiant,
        "source": source,
        "titre": titre,
        "texte": texte.strip(),
        "mots_cles": mots,
        "usage": usage,
    }
    if questions is not None:
        passage["questions"] = questions
    passages.append(passage)


def collecter_passages(frython, fryfri, connaissances):
    """Construit les passages documentaires et de corpus."""
    passages = []
    signatures = []
    base_doc = []
    signatures_doc = []
    compte_sources = Counter()

    def ajouter_doc(source, titre, texte, questions=None, prefixe="doc"):
        if not texte or len(texte.strip()) < 50:
            return
        if est_doublon(texte, signatures_doc, 0.5):
            return
        signatures_doc.append(signature_mots(texte))
        nombre = sum(1 for p in base_doc if p["id"].startswith(prefixe + "-")) + 1
        entree = {
            "id": "%s-%03d" % (prefixe, nombre),
            "source": source,
            "titre": titre,
            "texte": texte.strip(),
            "mots_cles": extraire_mots_cles(texte, titre),
        }
        if questions is not None:
            entree["questions"] = questions
        base_doc.append(entree)
        compte_sources[source] += 1

    # 1. Documentation officielle Frython : documentation.md + README.md.
    for nom in ["documentation.md", "README.md"]:
        chemin = frython / nom
        if not chemin.exists():
            continue
        markdown = nettoyer_markdown(lire(chemin))
        for titre, corps in decouper_sections(markdown, 3):
            if any(t.lower() in titre.lower() for t in TITRES_IGNORES):
                continue
            blocs = decouper_blocs(corps)
            for i, bloc in enumerate(blocs):
                titre_bloc = titre if len(blocs) == 1 else "%s (%d/%d)" % (titre, i + 1, len(blocs))
                ajouter_doc("frython/" + nom, titre_bloc, bloc)
                ajouter_passage(passages, signatures, "frython/" + nom, titre_bloc, bloc, "documentation")

    # 2. FAQ officielles (paires question / réponse).
    faq = []
    for nom in ["documentation.md", "README.md"]:
        chemin = frython / nom
        if chemin.exists():
            faq.extend(extraire_faq(nettoyer_markdown(lire(chemin)), "frython/" + nom))

    # 3. Corpus d'entraînement : références, exemples, paquets officiels.
    for nom in ["llms.txt", "llms-full.txt"]:
        chemin = frython / nom
        if not chemin.exists():
            continue
        texte = nettoyer_markdown(lire(chemin))
        # llms-full.txt sépare ses parties par des lignes de tirets.
        if nom == "llms-full.txt":
            parties = re.split(r"\n-{10,}\n", texte)
            for partie in parties:
                lignes = [l.strip() for l in partie.strip().split("\n") if l.strip()]
                if len(lignes) < 2:
                    continue
                titre = lignes[0][:120]
                corps = "\n".join(lignes[1:])
                for bloc in decouper_blocs(corps, 1100):
                    ajouter_passage(passages, signatures, "frython/" + nom, titre, bloc, "corpus")
        else:
            for titre, corps in decouper_sections(texte, 2):
                for bloc in decouper_blocs(corps, 1100):
                    ajouter_passage(passages, signatures, "frython/" + nom, titre, bloc, "corpus")

    fonctions = frython / "docs" / "fonctions-francais.md"
    if fonctions.exists():
        texte = nettoyer_markdown(lire(fonctions))
        lignes_table = [l for l in texte.split("\n") if l.startswith("|")]
        paquet = []
        for i, ligne in enumerate(lignes_table):
            paquet.append(ligne)
            if len(paquet) >= 28:
                ajouter_passage(passages, signatures, "frython/docs/fonctions-francais.md",
                                "Correspondance française des fonctions et méthodes",
                                "\n".join(paquet), "corpus")
                paquet = paquet[:2]
        if len(paquet) > 2:
            ajouter_passage(passages, signatures, "frython/docs/fonctions-francais.md",
                            "Correspondance française des fonctions et méthodes",
                            "\n".join(paquet), "corpus")

    exemples = frython / "examples"
    if exemples.is_dir():
        for chemin in sorted(exemples.glob("*.fy")):
            texte = lire(chemin).strip()
            if len(texte) < 60:
                continue
            titre = "Exemple Frython : " + chemin.stem.replace("_", " ")
            ajouter_passage(passages, signatures, "frython/examples/" + chemin.name,
                            titre, texte[:2400], "corpus")

    biblio = frython / "bibliotheque"
    if biblio.is_dir():
        for chemin in sorted(biblio.glob("*/README.md")):
            texte = nettoyer_markdown(lire(chemin))
            nom = chemin.parent.name
            for i, bloc in enumerate(decouper_blocs(texte, 1100)):
                ajouter_passage(passages, signatures, "frython/bibliotheque/%s/README.md" % nom,
                                "Paquet officiel " + nom, bloc, "corpus")

    # 4. fryfri : README général + README des 80 paquets + sources (corpus).
    if fryfri:
        chemin = fryfri / "README.md"
        if chemin.exists():
            markdown = nettoyer_markdown(lire(chemin))
            for titre, corps in decouper_sections(markdown, 2):
                if any(t.lower() in titre.lower() for t in TITRES_IGNORES):
                    continue
                for bloc in decouper_blocs(corps, 1100):
                    ajouter_passage(passages, signatures, "fryfri/README.md", titre, bloc, "corpus")
        paquets = fryfri / "paquets"
        if paquets.is_dir():
            for dossier in sorted(paquets.iterdir()):
                if not dossier.is_dir():
                    continue
                nom = dossier.name
                lireme = dossier / "README.md"
                if lireme.exists():
                    texte = nettoyer_markdown(lire(lireme))
                    for bloc in decouper_blocs(texte, 1000):
                        ajouter_passage(passages, signatures, "fryfri/paquets/%s/README.md" % nom,
                                        "Paquet fryfri " + nom, bloc, "corpus")
                source = dossier / "source"
                if source.is_dir():
                    for fichier in sorted(source.glob("*.fy")):
                        code = lire(fichier).strip()
                        if len(code) < 80:
                            continue
                        ajouter_passage(passages, signatures, "fryfri/paquets/%s/source/%s" % (nom, fichier.name),
                                        "Code source du paquet " + nom, code[:2600], "corpus")

    # 5. Sujets vérifiés et paquets de frython-ai (corpus).
    for sujet in connaissances.get("sujets", []):
        texte = "Questions : " + " | ".join(sujet.get("questions", [])) + "\nRéponse : " + sujet.get("reponse", "")
        ajouter_passage(passages, signatures, "frython-ai/connaissances.json",
                        "Sujet vérifié " + sujet.get("id", ""), texte, "corpus")
    for nom, paquet in connaissances.get("paquets", {}).items():
        texte = paquet.get("description", "")
        if paquet.get("exemple"):
            texte += "\nExemple :\n" + paquet["exemple"]
        ajouter_passage(passages, signatures, "frython-ai/connaissances.json",
                        "Paquet fryfri " + nom, texte, "corpus")

    # Mots-clés plus discriminants (tf × idf) et questions synthétiques.
    affiner_mots_cles(base_doc)
    for passage in passages:
        passage["questions"] = questions_pour_passage(passage["titre"], passage["mots_cles"])
    for passage in base_doc:
        if "questions" not in passage:
            passage["questions"] = questions_pour_passage(passage["titre"], passage["mots_cles"])

    return passages, base_doc, faq, compte_sources


# ---------------------------------------------------------------------------
# Augmentation des intentions (10 classes) — phrases générées, contrôlées.
# ---------------------------------------------------------------------------

OBJECTIFS = {
    "question": 1400, "salutation": 170, "etat": 130, "remerciement": 170,
    "au_revoir": 150, "suivi": 300, "mecontentement": 170, "confirmation": 150,
    "annulation": 150, "hors_sujet": 320,
}

ACTIONS = [
    "installer", "désinstaller", "retirer", "créer", "mettre à jour", "lister",
    "utiliser", "importer", "exécuter", "déclarer", "écrire", "afficher", "trouver",
    "comprendre", "apprendre", "lancer", "publier", "tester", "configurer", "ajouter",
    "supprimer", "appeler", "définir", "modifier", "enregistrer"
]
OBJETS = [
    "un paquet frython", "un paquet avec frython", "un paquet fryfri", "le paquet geometrie",
    "le paquet pytorch", "un paquet local", "frya", "le modèle de frya",
    "le modèle d'intentions", "une fonction en frython", "une classe en frython",
    "une boucle en frython", "un module frython", "le dépôt fryfri", "les options de frython",
    "une commande frython", "un fichier .fy", "un script frython", "la version de frython",
    "le site frython", "l'installateur frython", "la documentation frython",
    "une erreur en frython", "les types frython", "un dictionnaire en frython",
    "une liste en frython", "la bibliothèque officielle", "le classifieur d'intentions",
    "la base de connaissances de frya", "le fichier connaissances json",
    "un sujet vérifié", "les connaissances de frya", "la mémoire de frya",
    "un exemple de paquet", "le paquet donnees_json", "le paquet recherche_texte",
    "la régression logistique", "l'index tf-idf", "le moteur de dialogue",
    "un paquet sur fryfri", "le dépôt frython", "le langage frython",
]
TEMPLATES_QUESTION = [
    "comment {a} {o} ?", "comment faire pour {a} {o} ?", "comment on {a} {o} ?",
    "comment peut-on {a} {o} ?", "quel est le moyen de {a} {o} ?",
    "peux-tu m'expliquer comment {a} {o} ?", "j'aimerais savoir comment {a} {o}",
    "sais-tu comment {a} {o} ?", "dis-moi comment {a} {o}", "est-ce que tu sais {a} {o} ?",
    "explique-moi comment {a} {o} ?", "quelle est la commande pour {a} {o} ?",
    "y a-t-il une méthode pour {a} {o} ?", "de quelle façon {a} {o} ?",
    "comment est-ce qu'on {a} {o} ?", "tu peux me dire comment {a} {o} ?",
]

PAYS = ["l'australie", "le canada", "le japon", "l'italie", "l'espagne", "le brésil", "le mexique",
        "la norvège", "la suède", "la pologne", "le portugal", "la grèce", "la turquie", "le maroc",
        "le sénégal", "la belgique", "la suisse", "l'autriche", "l'irlande", "l'islande",
        "la nouvelle-zélande", "l'argentine", "le chili", "le pérou", "la thaïlande", "le vietnam"]
PLATS = ["une pizza", "une quiche", "un gâteau au chocolat", "une tarte aux pommes", "des crêpes",
         "un risotto", "une paella", "un curry", "une soupe", "des lasagnes", "un couscous",
         "une ratatouille", "un gratin", "des pâtes", "un rôti", "une brioche", "un tiramisu"]
VILLES = ["paris", "lyon", "marseille", "montréal", "bruxelles", "genève", "londres", "rome",
          "madrid", "berlin", "tokyo", "new york", "sydney", "le caire", "lisbonne", "dakar"]
OBJETS_OOD = ["un iphone", "une voiture", "un vélo", "un ordinateur", "une télévision", "un canapé",
              "un billet d'avion", "une paire de chaussures", "un téléphone", "une montre"]
LIVRES = ["le petit prince", "les misérables", "notre-dame de paris", "le comte de monte-cristo",
          "madame bovary", "germinal", "l'étranger", "le rouge et le noir"]
ACTIVITES = ["la guitare", "le piano", "la natation", "le dessin", "la peinture", "le vélo",
             "la cuisine", "l'espagnol", "l'anglais", "les échecs", "le tricot", "la photo"]
SUJETS_OOD = ["la tour eiffel", "rome", "la grèce antique", "napoléon", "la révolution française",
              "les pyramides d'égypte", "la soie", "le papier", "l'imprimerie"]
MALADIES = ["un rhume", "une piqûre de moustique", "un mal de tête", "une brûlure", "un mal de gorge"]
EVENEMENTS = ["le tournoi de tennis", "le match de football", "la coupe du monde", "le tour de france",
              "les jeux olympiques", "le championnat de basket"]
CATEGORIES = ["un film", "un livre", "un groupe de rock", "un restaurant", "un sport", "un téléphone",
              "une série", "un jeu vidéo"]
JEUX = ["aux échecs", "au football", "au tennis", "aux cartes", "au basket", "au piano"]
LOGICIELS_OOD = ["chrome", "zoom", "vlc", "skype", "discord", "telegram", "steam", "minecraft",
                 "fortnite", "photoshop", "word", "excel", "whatsapp", "opera", "paint"]
SYSTEMES_OOD = ["macos", "linux", "ubuntu", "ios", "android", "debian", "fedora"]
CHOSES_OOD = ["un compte instagram", "une photo", "un fichier pdf", "un message", "une application",
              "un e-mail", "un contact", "une vidéo", "un dossier"]
GESTIONNAIRES_OOD = ["pypi", "composer", "cargo", "maven", "gem", "homebrew", "conda"]
NOMS_SALUTATION = ["frya", "à toi", "à tous", "tout le monde", "les amis", "frya !", "!"]
OBJETS_MERCI = ["ta réponse", "ton aide", "l'exemple", "l'explication", "les infos", "le coup de main",
                "ta patience", "la piste", "le lien", "les précisions"]
ACTIONS_SUIVI = ["l'installer", "le désinstaller", "le retirer", "le créer", "le mettre à jour",
                 "le publier", "l'utiliser", "le lancer", "l'importer", "le tester", "l'afficher",
                 "le configurer", "le renommer", "le partager"]
NOMS_SUIVI = ["sa version", "son auteur", "sa documentation", "les paquets officiels", "la mise à jour",
              "son installation", "son rôle", "son nom", "son exemple", "sa réponse", "son code",
              "les autres paquets", "la suite", "son fonctionnement"]
ADJ_MECONTENTEMENT = ["fausse", "nulle", "mauvaise", "hors sujet", "incomplète", "inutile", "erronée",
                      "trop courte", "à côté", "décevante"]
PHRASES_CONFIRMATION = ["oui", "d'accord", "ok", "très bien", "parfait", "c'est ça", "exactement",
                        "tout à fait", "volontiers", "bien sûr", "effectivement", "carrément",
                        "oui je veux", "ça me va", "oui c'est bien ça"]
PHRASES_ANNULATION = ["non", "non merci", "annule", "laisse tomber", "pas maintenant", "stop",
                      "arrête", "oublie", "pas besoin", "finalement non", "plus tard", "pas question",
                      "je ne veux plus", "on arrête", "non pas ça"]


def phrases_hors_sujet():
    gabarits = []
    for pays in PAYS:
        gabarits.append("quelle est la capitale de %s ?" % pays)
    for plat in PLATS:
        gabarits.append("comment cuisiner %s ?" % plat)
        gabarits.append("quelle est la recette de %s ?" % plat)
    for ville in VILLES:
        gabarits.append("quel temps fait-il à %s ?" % ville)
    for objet in OBJETS_OOD:
        gabarits.append("quel est le prix de %s ?" % objet)
        gabarits.append("où acheter %s ?" % objet)
    for livre in LIVRES:
        gabarits.append("qui a écrit %s ?" % livre)
    for activite in ACTIVITES:
        gabarits.append("comment apprendre %s ?" % activite)
    for sujet in SUJETS_OOD:
        gabarits.append("raconte-moi l'histoire de %s" % sujet)
    for mal in MALADIES:
        gabarits.append("comment soigner %s ?" % mal)
    for evenement in EVENEMENTS:
        gabarits.append("qui a gagné %s ?" % evenement)
    for categorie in CATEGORIES:
        gabarits.append("recommande-moi %s" % categorie)
        gabarits.append("quel est le meilleur %s ?" % categorie)
    for jeu in JEUX:
        gabarits.append("comment jouer %s ?" % jeu)
    for logiciel in LOGICIELS_OOD:
        gabarits.append("comment installer %s ?" % logiciel)
        gabarits.append("comment désinstaller %s ?" % logiciel)
        gabarits.append("comment mettre à jour %s ?" % logiciel)
    for systeme in SYSTEMES_OOD:
        gabarits.append("quelle est la version de %s ?" % systeme)
    for chose in CHOSES_OOD:
        gabarits.append("comment supprimer %s ?" % chose)
        gabarits.append("comment créer %s ?" % chose)
    for gestionnaire in GESTIONNAIRES_OOD:
        gabarits.append("combien de paquets dans %s ?" % gestionnaire)
    gabarits.extend([
        "quelle heure est-il à tokyo ?", "combien de calories dans une pomme ?",
        "pourquoi le ciel est bleu ?", "comment faire pousser des tomates ?",
        "explique-moi la photosynthèse", "comment fonctionne un moteur à essence ?",
        "traduis bonjour en allemand", "écris-moi un poème sur la mer",
        "combien de jours dans une année ?", "quel est le sens de la vie ?",
        "comment dormir mieux ?", "comment apprendre la guitare ?",
        "résume le livre les misérables", "qui a peint la joconde ?",
        "comment calculer une dérivée ?", "comment voyager pas cher ?",
    ])
    return gabarits


def phrases_question():
    gabarits = []
    for action in ACTIONS:
        for objet in OBJETS:
            for modele in TEMPLATES_QUESTION[:8]:
                gabarits.append(modele.format(a=action, o=objet))
    random.shuffle(gabarits)
    return gabarits


def phrases_salutation():
    base = ["bonjour", "salut", "bonsoir", "coucou", "hello", "hey", "slt", "bjr", "cc", "yo", "plop",
            "salutations", "bonjour bonjour", "salut salut"]
    resultat = []
    for mot in base:
        resultat.append(mot)
        for nom in NOMS_SALUTATION:
            resultat.append("%s %s" % (mot, nom))
            resultat.append("%s, %s" % (mot, nom))
    return resultat


def phrases_etat():
    base = ["comment tu vas", "comment vas-tu", "ça va", "tu vas bien", "comment ça va", "tu es en forme",
            "quoi de neuf", "comment se passe ta journée", "tu te portes bien", "ça roule", "tu es là",
            "tu es prêt", "tu as la pêche", "la forme", "tout va bien", "comment va la vie",
            "tu tiens le coup", "tu es d'attaque", "comment va la forme", "ça gaze", "tu es disponible"]
    suffixes = ["", " ?", " aujourd'hui ?", " frya ?", " en ce moment ?", " ?"]
    return [b + s for b in base for s in suffixes]


def phrases_remerciement():
    resultat = ["merci", "merci beaucoup", "merci bien", "merci infiniment", "mille mercis", "mrc",
                "top merci", "nickel merci", "parfait merci", "super merci", "je te remercie",
                "je vous remercie", "merci à toi", "merci à vous"]
    for objet in OBJETS_MERCI:
        resultat.append("merci pour %s" % objet)
        resultat.append("merci bien pour %s" % objet)
        resultat.append("je te remercie pour %s" % objet)
        resultat.append("merci beaucoup pour %s frya" % objet)
        resultat.append("super merci pour %s" % objet)
        resultat.append("c'est très clair, merci pour %s" % objet)
    return resultat


def phrases_au_revoir():
    base = ["au revoir", "à bientôt", "à plus", "à plus tard", "bye", "bye bye", "bonne journée",
            "bonne soirée", "bonne nuit", "à la prochaine", "ciao", "je m'en vais", "je te laisse",
            "je vous laisse", "bonne continuation", "porte-toi bien", "au plaisir", "à demain",
            "à tout à l'heure", "exit", "quitter", "quit", "je dois y aller", "on se revoit plus tard",
            "bonne fin de journée", "salut à plus", "à la revoyure", "prends soin de toi"]
    suffixes = ["", " !", " frya", " frya !", " et merci", " à tous"]
    return [b + s for b in base for s in suffixes]


def phrases_suivi():
    resultat = ["et un exemple ?", "un exemple ?", "et ensuite ?", "et après ?", "montre-moi",
                "montre un exemple", "encore", "continue", "développe", "développe un peu",
                "tu peux préciser ?", "tu peux détailler ?", "donne plus de détails",
                "c'est où ?", "combien ?", "pourquoi ?", "comment ça ?", "et alors ?", "et donc ?",
                "pareil ?", "pareil pour les autres ?", "et la suite ?", "et du coup ?"]
    for action in ACTIONS_SUIVI:
        resultat.append("et %s ?" % action)
        resultat.append("et pour %s ?" % action)
        resultat.append("comment %s ?" % action)
        resultat.append("et comment %s ?" % action)
        resultat.append("et si je veux %s ?" % action)
    for nom in NOMS_SUIVI:
        resultat.append("et %s ?" % nom)
        resultat.append("et pour %s ?" % nom)
        resultat.append("et quelle est %s ?" % nom)
    return resultat


def phrases_mecontentement():
    resultat = ["tu te trompes", "c'est faux", "c'est nul", "ça ne marche pas", "c'est inutile",
                "n'importe quoi", "tu n'as rien compris", "je ne suis pas content", "je ne suis pas contente",
                "je suis déçu", "je suis déçue", "tu as tort", "c'est erroné", "pas utile",
                "tu ne m'aides pas", "cela ne fonctionne pas", "tu réponds à côté", "c'est incorrect",
                "tu racontes n'importe quoi", "ce n'est pas ce que j'ai demandé"]
    for adjectif in ADJ_MECONTENTEMENT:
        resultat.append("ta réponse est %s" % adjectif)
        resultat.append("cette réponse est %s" % adjectif)
        resultat.append("ta réponse est complètement %s" % adjectif)
    resultat.extend([
        "ça ne fonctionne pas du tout", "ça ne répond pas à ma question", "je n'ai pas eu ma réponse",
        "ce n'est vraiment pas ce que je voulais", "tu me racontes des bêtises", "réponse hors sujet",
        "je suis très mécontent", "je suis très mécontente", "vraiment pas bon", "c'est vraiment mauvais",
        "tu te contredis", "tu fais des erreurs", "ce n'est pas juste", "ce n'est pas ça du tout",
    ])
    return resultat


def phrases_confirmation():
    suffixes = ["", " merci", " frya", " c'est ça", " continue", " !", " très bien"]
    return [p + s for p in PHRASES_CONFIRMATION for s in suffixes]


def phrases_annulation():
    suffixes = ["", " merci", " frya", " finalement", " pour l'instant", " !"]
    return [p + s for p in PHRASES_ANNULATION for s in suffixes]


GENERATEURS = {
    "question": phrases_question,
    "salutation": phrases_salutation,
    "etat": phrases_etat,
    "remerciement": phrases_remerciement,
    "au_revoir": phrases_au_revoir,
    "suivi": phrases_suivi,
    "mecontentement": phrases_mecontentement,
    "confirmation": phrases_confirmation,
    "annulation": phrases_annulation,
    "hors_sujet": phrases_hors_sujet,
}


def generer_intentions(intentions_existantes, textes_evaluation):
    """Fusionne les phrases existantes et les phrases générées (sans doublon)."""
    resultat = {}
    stats = {}
    for intention, objectif in OBJECTIFS.items():
        vues = set()
        liste = []
        for phrase in intentions_existantes.get(intention, []):
            cle = normaliser(phrase)
            if cle and cle not in vues and cle not in textes_evaluation:
                vues.add(cle)
                liste.append(phrase)
        base = len(liste)
        candidats = GENERATEURS[intention]()
        random.shuffle(candidats)
        for phrase in candidats:
            if len(liste) >= objectif:
                break
            phrase = " ".join(phrase.split())
            cle = normaliser(phrase)
            if not cle or cle in vues or cle in textes_evaluation:
                continue
            if len(cle) < 2:
                continue
            vues.add(cle)
            liste.append(phrase)
        random.shuffle(liste)
        resultat[intention] = liste
        stats[intention] = {"existantes": base, "total": len(liste), "generees": len(liste) - base}
    return resultat, stats


def main():
    parseur = argparse.ArgumentParser(description="Construit la grande base de frython-ai.")
    parseur.add_argument("--frython", default=str(RACINE / "sources" / "frython"), help="dossier du dépôt frython")
    parseur.add_argument("--fryfri", default=str(RACINE / "sources" / "fryfri"), help="dossier du dépôt fryfri")
    parseur.add_argument("--sortie-base", default=str(RACINE / "donnees" / "grande_base.json"))
    parseur.add_argument("--sortie-documentaire", default=str(RACINE / "donnees" / "base_documentaire.json"))
    parseur.add_argument("--sans-augmentation", action="store_true", help="ne pas augmenter les intentions")
    arguments = parseur.parse_args()

    frython = Path(arguments.frython)
    fryfri = Path(arguments.fryfri)
    if not (frython / "documentation.md").exists():
        raise SystemExit("Erreur : documentation.md introuvable dans %s\nLancez d'abord : python outils/collecter_sources.py" % frython)
    if not fryfri.exists():
        print("Avertissement : dossier fryfri introuvable (%s), la base sera plus petite." % fryfri)
        fryfri = None

    connaissances = json.loads((RACINE / "donnees" / "connaissances.json").read_text(encoding="utf-8"))
    intentions = json.loads((RACINE / "donnees" / "intentions.json").read_text(encoding="utf-8"))["intentions"]
    evaluation = json.loads((RACINE / "donnees" / "evaluation.json").read_text(encoding="utf-8"))
    textes_evaluation = {normaliser(cas["texte"]) for cas in evaluation["intentions"]}

    print("Lecture des sources...")
    passages, base_doc, faq, compte_sources = collecter_passages(frython, fryfri, connaissances)
    print("  passages :", len(passages), "| base documentaire :", len(base_doc), "| FAQ :", len(faq))

    if arguments.sans_augmentation:
        intentions_finales = intentions
        stats_intentions = {k: {"existantes": len(v), "total": len(v), "generees": 0} for k, v in intentions.items()}
    else:
        print("Augmentation des intentions...")
        intentions_finales, stats_intentions = generer_intentions(intentions, textes_evaluation)

    # Contrôle : aucune phrase d'évaluation dans l'entraînement.
    for intention, phrases in intentions_finales.items():
        for phrase in phrases:
            if normaliser(phrase) in textes_evaluation:
                raise SystemExit("Erreur : phrase d'évaluation présente dans l'entraînement (%s) : %r" % (intention, phrase))

    total_intentions = sum(len(v) for v in intentions_finales.values())
    questions_synthetiques = sum(len(p.get("questions", [])) for p in passages)
    usage = Counter(p["usage"] for p in passages)
    caracteres = sum(len(p["texte"]) for p in passages)
    caracteres_doc = sum(len(p["texte"]) for p in base_doc)

    grande_base = {
        "format": "frython-ai/grande-base",
        "version": 1,
        "date_maj": DATE_MAJ,
        "sources": {
            "frython": str(arguments.frython).replace("\\", "/"),
            "fryfri": str(arguments.fryfri).replace("\\", "/"),
            "fichiers_documentation": dict(compte_sources),
        },
        "statistiques": {
            "passages": len(passages),
            "passages_documentation": usage.get("documentation", 0),
            "passages_corpus": usage.get("corpus", 0),
            "caracteres_passages": caracteres,
            "questions_synthetiques": questions_synthetiques,
            "faq_officielle": len(faq),
            "intentions_exemples": total_intentions,
            "intentions_detail": stats_intentions,
        },
        "passages": passages,
        "faq_officielle": faq,
        "intentions": intentions_finales,
    }

    base_documentaire = {
        "format": "frython-ai/base-documentaire",
        "version": 1,
        "date_maj": DATE_MAJ,
        "description": "Passages vérifiés de la documentation officielle Frython (documentation.md, README.md).",
        "statistiques": {
            "passages": len(base_doc),
            "caracteres": caracteres_doc,
            "sources": dict(compte_sources),
        },
        "passages": base_doc,
    }

    sortie_base = Path(arguments.sortie_base)
    sortie_base.parent.mkdir(parents=True, exist_ok=True)
    sortie_base.write_text(json.dumps(grande_base, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    sortie_doc = Path(arguments.sortie_documentaire)
    sortie_doc.write_text(json.dumps(base_documentaire, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")

    print("Grande base :", len(passages), "passages (%d doc, %d corpus), %.0f Ko de texte," %
          (usage.get("documentation", 0), usage.get("corpus", 0), caracteres / 1024.0),
          questions_synthetiques, "questions synthétiques,", total_intentions, "exemples d'intentions")
    print("  écrite :", sortie_base, "(%.0f Ko)" % (sortie_base.stat().st_size / 1024.0))
    print("Base documentaire :", len(base_doc), "passages, %.0f Ko de texte," % (caracteres_doc / 1024.0),
          len(faq), "paires FAQ")
    print("  écrite :", sortie_doc, "(%.0f Ko)" % (sortie_doc.stat().st_size / 1024.0))
    for intention in sorted(stats_intentions):
        detail = stats_intentions[intention]
        print("  %-15s %4d (%d existantes + %d générées)" % (intention, detail["total"], detail["existantes"], detail["generees"]))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as erreur:
        print("Erreur :", erreur, file=sys.stderr)
        sys.exit(1)
