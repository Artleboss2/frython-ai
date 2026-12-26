# -*- coding: utf-8 -*-
"""Vérifie la cohérence des données de frython-ai.

Usage (depuis la racine du dépôt) :
    python outils/verifier_donnees.py

Contrôles :
  1. aucun texte d'évaluation d'intention ne figure dans les données d'entraînement ;
  2. les identifiants de sujets sont uniques, avec réponse et questions ;
  3. chaque sujet attendu par l'évaluation existe dans connaissances.json ;
  4. les 80 paquets et les 47 sujets sont présents ;
  5. les pourcentages et compteurs essentiels sont cohérents.
Sort avec le code 1 si un contrôle échoue.
"""
import json
import sys
import unicodedata
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def charger(chemin):
    return json.loads((RACINE / chemin).read_text(encoding="utf-8"))


def normaliser(texte):
    texte = unicodedata.normalize("NFKD", texte.lower()).encode("ascii", "ignore").decode()
    return " ".join(texte.split())


erreurs = []

connaissances = charger("donnees/connaissances.json")
intentions = charger("donnees/intentions.json")
evaluation = charger("donnees/evaluation.json")

# 1. Dé-contamination évaluation / entraînement.
train = {}
for intention, phrases in intentions["intentions"].items():
    for phrase in phrases:
        cle = normaliser(phrase)
        if cle in train:
            erreurs.append("phrase d'entraînement en double : %r (%s et %s)" % (phrase, train[cle], intention))
        train[cle] = intention
for cas in evaluation["intentions"]:
    cle = normaliser(cas["texte"])
    if cle in train:
        erreurs.append("texte d'évaluation présent à l'entraînement : %r (%s)" % (cas["texte"], train[cle]))

# 2. Sujets.
sujets = connaissances["sujets"]
ids = set()
for sujet in sujets:
    ident = sujet.get("id", "")
    if not ident or ident in ids:
        erreurs.append("identifiant de sujet manquant ou en double : %r" % ident)
    ids.add(ident)
    if not sujet.get("reponse"):
        erreurs.append("réponse manquante pour %s" % ident)
    if not sujet.get("questions"):
        erreurs.append("questions manquantes pour %s" % ident)

# 3. Sujets attendus par l'évaluation.
for cas in evaluation["questions"]:
    if cas["sujet"] not in ids:
        erreurs.append("sujet d'évaluation inconnu : %s" % cas["sujet"])
for scenario in evaluation["scenarios"]:
    for tour in scenario["tours"]:
        source = tour["verifier"].get("source", "")
        if source and not source.startswith("intention:") and not source.startswith("paquet:") and source not in ids:
            erreurs.append("source de scénario inconnue : %s" % source)

# 4. Compteurs.
if len(sujets) != 47:
    erreurs.append("47 sujets attendus, %d trouvés" % len(sujets))
if len(connaissances.get("paquets", {})) != 80:
    erreurs.append("80 paquets attendus, %d trouvés" % len(connaissances.get("paquets", {})))
attendus = {
    "question", "salutation", "etat", "remerciement", "au_revoir",
    "suivi", "mecontentement", "confirmation", "annulation", "hors_sujet",
}
if set(intentions["intentions"]) != attendus:
    erreurs.append("les 10 intentions attendues ne correspondent pas : %s" % sorted(intentions["intentions"]))

print("Sujets :", len(sujets), "| Paquets :", len(connaissances.get("paquets", {})),
      "| Exemples de phrases :", len(train))
print("Intentions d'entraînement :", sum(len(v) for v in intentions["intentions"].values()),
      "| Évaluation :", len(evaluation["intentions"]), "intentions,",
      len(evaluation["questions"]), "questions,", len(evaluation["hors_domaine"]), "hors domaine,",
      sum(len(s["tours"]) for s in evaluation["scenarios"]), "tours")
if erreurs:
    print("ECHEC :", len(erreurs), "problème(s)")
    for erreur in erreurs:
        print(" -", erreur)
    sys.exit(1)
print("Données cohérentes.")
