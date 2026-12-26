"""Évalue Frya sur des jeux tenus à l'écart de l'entraînement.

À lancer depuis la racine du dépôt frython-ai (après « frython entrainer.fy ») :
    frython evaluer.fy

Mesures :
  1. intentions : exactitude du classifieur sur des phrases jamais vues ;
  2. questions : le bon sujet vérifié est-il retrouvé (source attendue) ?
  3. hors domaine : Frya s'abstient-elle sur des questions hors sujet ?
  4. scénarios multi-tours : intentions, sources, entités, attentes, contexte.

Le rapport complet est écrit dans resultats/evaluation.json. Le script sort
avec le code 1 si un objectif n'est pas atteint.
"""

importer fichiers, systeme
importer donnees_json, classification_texte, frya

CHEMIN_CONNAISSANCES = "donnees/connaissances.json"
CHEMIN_REPONSES = "donnees/reponses.json"
CHEMIN_MODELE = "modele/intentions.json"
CHEMIN_EVALUATION = "donnees/evaluation.json"
CHEMIN_RESULTAT = "resultats/evaluation.json"

OBJECTIF_INTENTIONS = 0.90
OBJECTIF_QUESTIONS = 0.90
OBJECTIF_HORS_DOMAINE = 1.0


def echouer(message):
    afficher("Erreur :", message)
    afficher("Lancez ce script depuis la racine du dépôt frython-ai.")
    systeme.sortie(1)


def charger_json(chemin):
    si fichiers.existe(chemin) == Faux:
        echouer("fichier introuvable : " + chemin)
    essayer:
        retourner donnees_json.analyser(fichiers.lire_texte(chemin))
    sauf Erreur comme e:
        echouer("JSON invalide dans " + chemin + " : " + chaine(e))
    retourner Rien


def pourcentage(partie, total):
    si total == 0:
        retourner 0.0
    retourner arrondir(100.0 * partie / (total * 1.0), 1)


def affichable(valeur):
    si valeur == Rien:
        retourner "aucun"
    si valeur == Vrai:
        retourner "vrai"
    si valeur == Faux:
        retourner "faux"
    retourner chaine(valeur)


def verifier_tour(resultat, verif):
    problemes = []
    pour cle dans ["intention", "source", "entite", "abstention", "termine"]:
        si cle dans verif:
            attendu = verif[cle]
            obtenu = resultat[cle]
            si attendu != obtenu:
                problemes.ajouter(cle + " : attendu " + affichable(attendu) + ", obtenu " + affichable(obtenu))
    pour extrait dans verif.obtenir("contient", []):
        si resultat["reponse"].trouver(extrait) < 0:
            problemes.ajouter("réponse sans « " + extrait + " »")
    pour extrait dans verif.obtenir("absent", []):
        si resultat["reponse"].trouver(extrait) >= 0:
            problemes.ajouter("réponse contient « " + extrait + " »")
    retourner problemes


afficher("=== Évaluation de Frya ===")

si fichiers.existe(CHEMIN_MODELE) == Faux:
    echouer("modèle introuvable : " + CHEMIN_MODELE + " (lancez d'abord : frython entrainer.fy)")

connaissances = charger_json(CHEMIN_CONNAISSANCES)
reponses = charger_json(CHEMIN_REPONSES)
modele_donnees = charger_json(CHEMIN_MODELE)
evaluation = charger_json(CHEMIN_EVALUATION)

essayer:
    assistant = frya.Assistant(connaissances, modele_donnees, reponses)
sauf Erreur comme e:
    echouer("initialisation de Frya impossible : " + chaine(e))

# 1. Intentions tenues à l'écart de l'entraînement.
cas_intentions = evaluation["intentions"]
textes = []
etiquettes = []
pour cas dans cas_intentions:
    textes.ajouter(cas["texte"])
    etiquettes.ajouter(cas["intention"])
resultat_intentions = assistant.classifieur.evaluation(textes, etiquettes)
taux_intentions = resultat_intentions["exactitude"]
afficher("1. Intentions :", resultat_intentions["correctes"], "/", resultat_intentions["total"], "soit", pourcentage(resultat_intentions["correctes"], resultat_intentions["total"]), "%")
pour erreur dans resultat_intentions["erreurs"]:
    afficher("   - erreur :", erreur["texte"], "| attendu", erreur["attendu"], "| obtenu", erreur["obtenu"], "| confiance", arrondir(erreur["confiance"], 2))

# 2. Questions vérifiées : la source attendue est le sujet de la base.
cas_questions = evaluation["questions"]
questions_reussies = 0
echecs_questions = []
pour cas dans cas_questions:
    assistant.reinitialiser()
    resultat = assistant.repondre(cas["texte"])
    si resultat["source"] == cas["sujet"]:
        questions_reussies += 1
    sinon:
        echecs_questions.ajouter({
            "texte": cas["texte"],
            "attendu": cas["sujet"],
            "obtenu": resultat["source"],
            "intention": resultat["intention"],
            "abstention": resultat["abstention"],
            "confiance": arrondir(resultat["confiance"], 3)
        })
afficher("2. Questions vérifiées :", questions_reussies, "/", longueur(cas_questions), "soit", pourcentage(questions_reussies, longueur(cas_questions)), "%")
pour echec dans echecs_questions:
    afficher("   - échec :", echec["texte"], "| attendu", echec["attendu"], "| obtenu", echec["obtenu"], "| intention", echec["intention"], "| abstention", affichable(echec["abstention"]))

# 3. Hors domaine : abstention attendue sur chaque question.
cas_hors_domaine = evaluation["hors_domaine"]
abstentions = 0
echecs_hors_domaine = []
pour texte dans cas_hors_domaine:
    assistant.reinitialiser()
    resultat = assistant.repondre(texte)
    si resultat["abstention"] == Vrai:
        abstentions += 1
    sinon:
        echecs_hors_domaine.ajouter({
            "texte": texte,
            "intention": resultat["intention"],
            "source": resultat["source"],
            "reponse": resultat["reponse"][:120]
        })
taux_hors_domaine = 0.0
si longueur(cas_hors_domaine) > 0:
    taux_hors_domaine = abstentions / (longueur(cas_hors_domaine) * 1.0)
afficher("3. Hors domaine (abstention attendue) :", abstentions, "/", longueur(cas_hors_domaine), "soit", pourcentage(abstentions, longueur(cas_hors_domaine)), "%")
pour echec dans echecs_hors_domaine:
    afficher("   - échec :", echec["texte"], "| obtenu", echec["source"], "|", echec["reponse"])

# 4. Scénarios multi-tours.
scenarios = evaluation["scenarios"]
tours_total = 0
tours_reussis = 0
echecs_scenarios = []
pour scenario dans scenarios:
    assistant.reinitialiser()
    numero = 0
    pour tour dans scenario["tours"]:
        numero += 1
        resultat = assistant.repondre(tour["message"])
        problemes = verifier_tour(resultat, tour["verifier"])
        tours_total += 1
        si longueur(problemes) == 0:
            tours_reussis += 1
        sinon:
            echecs_scenarios.ajouter({
                "scenario": scenario["nom"],
                "tour": numero,
                "message": tour["message"],
                "problemes": problemes,
                "obtenu": {
                    "intention": resultat["intention"],
                    "source": resultat["source"],
                    "entite": resultat["entite"],
                    "abstention": resultat["abstention"],
                    "termine": resultat["termine"],
                    "extrait": resultat["reponse"][:140]
                }
            })
afficher("4. Scénarios multi-tours :", tours_reussis, "/", tours_total, "tours réussis")
pour echec dans echecs_scenarios:
    afficher("   - échec :", echec["scenario"], "tour", echec["tour"], "|", echec["message"], "|", " ; ".join(echec["problemes"]))
    afficher("     obtenu :", echec["obtenu"]["intention"], echec["obtenu"]["source"], "| entité", affichable(echec["obtenu"]["entite"]), "|", echec["obtenu"]["extrait"])

objectifs_atteints = Vrai
si taux_intentions < OBJECTIF_INTENTIONS:
    objectifs_atteints = Faux
si longueur(cas_questions) > 0 et questions_reussies / (longueur(cas_questions) * 1.0) < OBJECTIF_QUESTIONS:
    objectifs_atteints = Faux
si taux_hors_domaine < OBJECTIF_HORS_DOMAINE:
    objectifs_atteints = Faux
si tours_reussis < tours_total:
    objectifs_atteints = Faux

si fichiers.existe("resultats") == Faux:
    fichiers.creer_dossier("resultats")
rapport = {
    "frya_version": frya.VERSION,
    "intentions": {
        "total": resultat_intentions["total"],
        "correctes": resultat_intentions["correctes"],
        "exactitude": arrondir(taux_intentions, 4),
        "matrice": resultat_intentions["matrice"],
        "erreurs": resultat_intentions["erreurs"]
    },
    "questions": {
        "total": longueur(cas_questions),
        "reussies": questions_reussies,
        "taux": arrondir(questions_reussies / (longueur(cas_questions) * 1.0), 4),
        "echecs": echecs_questions
    },
    "hors_domaine": {
        "total": longueur(cas_hors_domaine),
        "abstentions": abstentions,
        "taux": arrondir(taux_hors_domaine, 4),
        "echecs": echecs_hors_domaine
    },
    "scenarios": {
        "scenarios": longueur(scenarios),
        "tours": tours_total,
        "tours_reussis": tours_reussis,
        "echecs": echecs_scenarios
    },
    "objectifs": {
        "intentions_min": OBJECTIF_INTENTIONS,
        "questions_min": OBJECTIF_QUESTIONS,
        "hors_domaine_min": OBJECTIF_HORS_DOMAINE,
        "atteints": objectifs_atteints
    }
}
fichiers.ecrire_texte(CHEMIN_RESULTAT, donnees_json.formater(rapport, 2) + "\n")
afficher("Rapport écrit :", CHEMIN_RESULTAT)
si objectifs_atteints == Vrai:
    afficher("Objectifs atteints.")
sinon:
    afficher("Objectifs non atteints : voir les échecs ci-dessus.")
    systeme.sortie(1)
