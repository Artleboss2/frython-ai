"""Discussion en direct avec Frya dans le terminal.

À lancer depuis la racine du dépôt frython-ai :
    frython discuter.fy
    frython discuter.fy --debug

Commandes : « aide », « réinitialiser », « quitter ».
Frya fonctionne hors ligne : aucun message n'est envoyé sur Internet.
"""

importer fichiers, systeme
importer donnees_json, frya

CHEMIN_CONNAISSANCES = "donnees/connaissances.json"
CHEMIN_REPONSES = "donnees/reponses.json"
CHEMIN_MODELE = "modele/intentions.json"


def charger_json(chemin):
    si fichiers.existe(chemin) == Faux:
        afficher("Erreur : fichier introuvable :", chemin)
        afficher("Lancez discuter.fy depuis la racine du dépôt frython-ai.")
        systeme.sortie(1)
    retourner donnees_json.analyser(fichiers.lire_texte(chemin))


debug = Faux
pour argument dans systeme.arguments:
    si argument == "--debug":
        debug = Vrai

si fichiers.existe(CHEMIN_MODELE) == Faux:
    afficher("Erreur : modèle introuvable :", CHEMIN_MODELE)
    afficher("Lancez d'abord : frython entrainer.fy")
    systeme.sortie(1)

connaissances = charger_json(CHEMIN_CONNAISSANCES)
reponses = charger_json(CHEMIN_REPONSES)
modele = charger_json(CHEMIN_MODELE)
assistant = frya.Assistant(connaissances, modele, reponses)

afficher("Frya " + frya.VERSION + " — assistante Frython (hors ligne, base vérifiée)")
afficher("Commandes : « aide », « réinitialiser », « quitter ». Tapez votre message puis Entrée.")

tantque Vrai:
    essayer:
        message = saisir("Vous : ")
    sauf ErreurFinFichier:
        afficher("")
        casser
    propre = message.supprimer_espaces()
    si longueur(propre) == 0:
        continuer
    commande = propre.minuscule()
    si commande == "quitter" ou commande == "exit" ou commande == "quit" ou commande == "sortir":
        afficher("Frya : À bientôt !")
        casser
    si commande == "aide":
        afficher("Exemples : « Qui es-tu ? », « Comment installer geometrie ? », « Parle-moi de pytorch », « Combien de paquets dans fryfri ? ».")
        afficher("Relances : « Et un exemple ? », « Comment le désinstaller ? » ou « Et pour l'installer ? » s'appliquent au paquet en cours.")
        continuer
    si commande == "reinitialiser":
        assistant.reinitialiser()
        afficher("Frya : Mémoire effacée.")
        continuer
    resultat = assistant.repondre(message)
    afficher("Frya : " + resultat["reponse"])
    si debug == Vrai:
        entite = resultat["entite"]
        si entite == Rien:
            entite = "aucune"
        afficher("  [intention=" + resultat["intention"] + ", confiance=" + chaine(arrondir(resultat["confiance"], 2)) + ", source=" + resultat["source"] + ", entite=" + entite + ", abstention=" + chaine(resultat["abstention"]) + "]")
    si resultat["termine"] == Vrai:
        casser
