"""Paquet frya : moteur de l'assistante conversationnelle Frython.

Inspiré de Rasa (compréhension d'intentions, entités, gestion du dialogue) et
de LangChain (mémoire de conversation). Le moteur ne contient aucun fait :
toutes les connaissances viennent de la base vérifiée (connaissances.json),
les intentions d'un modèle entraîné (classification_texte) et les formules
de politesse de reponses.json. Quand aucune source fiable ne correspond, le
moteur s'abstient au lieu d'inventer.

Utilisation :
    importer frya
    assistant = frya.Assistant(connaissances, modele, reponses)
    resultat = assistant.repondre("Comment installer geometrie ?")
    afficher(resultat["reponse"])
"""

importer traitement_texte, recherche_texte, classification_texte

VERSION = "1.0.0"

# Action sur un paquet -> identifiant du sujet vérifié qui porte la réponse.
ACTIONS_SUJETS = {
    "retirer": "frython_paquet_retirer",
    "installer": "frython_paquet_installer",
    "creer": "frython_paquet_creer",
    "maj": "frython_paquet_maj"
}
INTERROGATIFS = [
    "qui", "que", "quoi", "quand", "comment", "pourquoi", "quel", "quell",
    "combien", "ou", "lequel", "lesquel", "laquell", "lesquell"
]
# Verbes et tournures de demande : utiles à la phrase mais pas au sujet.
MOTS_FAIBLES = [
    "expl", "expliqu", "montr", "donn", "dir", "dis", "parl", "racont",
    "trouv", "connaitr", "savoir", "vouloir", "voulai", "voudrai",
    "voudrait", "veu", "peu", "peut", "pouvoir", "fair", "demand", "aim",
    "besoin", "faut", "falloir"
]
# Termes qui ancrent une requête dans le domaine (produit, paquet, exemple).
ANCRES_PRODUIT = ["frython", "frya", "fryfri", "fy"]
ANCRES_EXEMPLE = ["exempl"]
# Marqueurs de la 2e personne : le message s'adresse à Frya.
MARQUEURS_PERSONNE = ["tu", "t", "te", "ton", "ta", "tes", "toi", "vous", "votre", "vos"]


def _options_par_defaut():
    retourner {
        "seuil_intention": 0.60,
        "seuil_faq": 0.30,
        "seuil_hors_sujet": 0.55,
        "couverture_min": 0.55,
        "variantes": Vrai
    }


class Assistant:
    """Assistante Frya : dialogue à domaine fermé, sans invention."""

    def __init__(soi, connaissances, modele, reponses, options=Rien):
        si type(connaissances) != type({}):
            lever ErreurValeur("connaissances invalides : un dictionnaire est attendu")
        si type(reponses) != type({}):
            lever ErreurValeur("reponses invalides : un dictionnaire est attendu")
        soi.options = _options_par_defaut()
        si options != Rien:
            pour cle dans options.cles():
                soi.options[cle] = options[cle]
        soi.connaissances = connaissances
        soi.paquets = connaissances.obtenir("paquets", {})
        soi.statuts = connaissances.obtenir("statuts", {})
        sujets = connaissances.obtenir("sujets", [])
        si type(sujets) != type([]) ou longueur(sujets) == 0:
            lever ErreurValeur("connaissances invalides : aucun sujet")
        soi.reponses = reponses
        for cle in ["salutation", "etat", "remerciement", "au_revoir", "mecontentement", "confirmation", "annulation", "hors_sujet", "abstention"]:
            liste = reponses.obtenir(cle, Rien)
            si type(liste) != type([]) ou longueur(liste) == 0:
                lever ErreurValeur("reponses invalides : clé manquante ou vide : " + cle)
        soi.classifieur = classification_texte.charger(modele)
        # Sujets de la base vérifiée + index TF-IDF pour retrouver le bon sujet.
        soi.sujets = sujets
        soi.sujets_par_id = {}
        soi.ids_sujets = []
        documents = []
        pour sujet dans sujets:
            id_sujet = sujet.obtenir("id", "")
            si id_sujet == "" ou id_sujet dans soi.sujets_par_id:
                lever ErreurValeur("connaissances invalides : identifiant de sujet manquant ou en double")
            si sujet.obtenir("reponse", "") == "":
                lever ErreurValeur("connaissances invalides : réponse manquante pour " + id_sujet)
            soi.sujets_par_id[id_sujet] = sujet
            soi.ids_sujets.ajouter(id_sujet)
            morceaux = []
            pour q dans sujet.obtenir("questions", []):
                morceaux.ajouter(q)
            pour mc dans sujet.obtenir("mots_cles", []):
                morceaux.ajouter(mc)
            morceaux.ajouter(sujet.obtenir("theme", ""))
            morceaux.ajouter(id_sujet.remplacer("_", " "))
            documents.ajouter(" ".joindre(morceaux))
        soi.index = recherche_texte.IndexTFIDF(documents)
        # Entités paquets (alias normalisés), avec gestion des noms ambigus.
        ambigus = {}
        pour a dans connaissances.obtenir("ambigus", []):
            ambigus[a] = Vrai
        forts = {}
        pour a dans connaissances.obtenir("ambigus_forts", []):
            forts[a] = Vrai
        entrees = []
        pour nom dans soi.paquets.cles():
            paquet = soi.paquets[nom]
            alias_liste = [traitement_texte.normaliser(nom)]
            pour a dans paquet.obtenir("alias", []):
                n_a = traitement_texte.normaliser(a)
                si longueur(n_a) > 0 et (n_a dans alias_liste) == Faux:
                    alias_liste.ajouter(n_a)
            pour a dans alias_liste:
                entrees.ajouter({
                    "alias": a,
                    "nom": nom,
                    "ambigu": (nom dans ambigus),
                    "fort": (nom dans forts)
                })
        soi.alias_entites = []
        pour entree dans entrees:
            position = longueur(soi.alias_entites)
            i = 0
            tantque i < longueur(soi.alias_entites):
                autre = soi.alias_entites[i]
                la = longueur(entree["alias"])
                lb = longueur(autre["alias"])
                avant = Faux
                si la > lb:
                    avant = Vrai
                sinonsi la == lb:
                    si entree["nom"] < autre["nom"]:
                        avant = Vrai
                    sinonsi entree["nom"] == autre["nom"] et entree["alias"] < autre["alias"]:
                        avant = Vrai
                si avant == Vrai:
                    position = i
                    casser
                i += 1
            soi.alias_entites.inserer(position, entree)
        soi.formules_debut = [
            "bonjour frya", "bonsoir frya", "salut frya", "coucou frya",
            "hello frya", "merci frya", "s il te plait frya",
            "s il vous plait frya", "bonjour a tous", "bonjour", "bonsoir",
            "salut", "coucou", "hello", "merci beaucoup", "merci bien", "merci",
            "s il te plait", "s il vous plait", "stp", "svp", "excuse moi",
            "excusez moi", "desole", "desolee", "euh", "heu", "alors",
            "donc", "dis moi", "dites moi", "peux tu me dire",
            "pouvez vous me dire", "j ai une question"
        ]
        soi.formules_fin = [
            "s il vous plait frya", "s il te plait frya", "s il vous plait",
            "s il te plait", "stp", "svp", "merci beaucoup frya",
            "merci beaucoup", "merci frya", "merci"
        ]
        soi.interrogatifs = {}
        pour mot dans INTERROGATIFS:
            soi.interrogatifs[mot] = Vrai
        soi.mots_faibles = {}
        pour mot dans MOTS_FAIBLES:
            soi.mots_faibles[mot] = Vrai
        soi.ancres_produit = {}
        pour mot dans ANCRES_PRODUIT:
            soi.ancres_produit[mot] = Vrai
        soi.ancres_exemple = {}
        pour mot dans ANCRES_EXEMPLE:
            soi.ancres_exemple[mot] = Vrai
        soi.marqueurs_personne = {}
        pour mot dans MARQUEURS_PERSONNE:
            soi.marqueurs_personne[mot] = Vrai
        soi.reinitialiser()

    def reinitialiser(soi):
        """Efface la mémoire de conversation (historique et contexte)."""
        soi.historique = []
        soi.sujet_courant = Rien
        soi.entite_courante = Rien
        soi.attente = Rien
        soi.attente_sujet = Rien
        soi.tour = 0

    def _variante(soi, cle):
        liste = soi.reponses.obtenir(cle, Rien)
        si type(liste) != type([]) ou longueur(liste) == 0:
            liste = soi.reponses["abstention"]
        si soi.options["variantes"] == Faux:
            retourner liste[0]
        index = (soi.tour - 1) % longueur(liste)
        retourner liste[index]

    def _construire(soi, reponse, intention, confiance, source, entite, abstention, termine):
        resultat = {
            "reponse": reponse,
            "intention": intention,
            "confiance": confiance,
            "source": source,
            "entite": entite,
            "abstention": abstention,
            "termine": termine
        }
        soi.historique.ajouter({
            "role": "frya",
            "reponse": reponse,
            "intention": intention,
            "source": source,
            "confiance": confiance,
            "abstention": abstention
        })
        retourner resultat

    def _contient(soi, texte, expressions):
        bourre = " " + texte + " "
        pour e dans expressions:
            si bourre.trouver(" " + e + " ") >= 0:
                retourner Vrai
        retourner Faux

    def _retirer_politesses(soi, texte_normalise):
        t = texte_normalise
        modifie = Vrai
        tantque modifie:
            modifie = Faux
            pour formule dans soi.formules_debut:
                si t == formule:
                    retourner ""
                si t.commencer_par(formule + " "):
                    t = t[longueur(formule):].supprimer_espaces()
                    modifie = Vrai
                    casser
        modifie = Vrai
        tantque modifie:
            modifie = Faux
            pour formule dans soi.formules_fin:
                si t == formule:
                    retourner ""
                si t.finir_par(" " + formule):
                    t = t[:longueur(t) - longueur(formule)].supprimer_espaces()
                    modifie = Vrai
                    casser
        retourner t

    def _trouver_entite(soi, texte_normalise):
        si longueur(texte_normalise) == 0:
            retourner Rien
        tokens = texte_normalise.diviser()
        qualifie = Faux
        pour mot in ["paquet", "paquets", "module", "modules"]:
            si mot dans tokens:
                qualifie = Vrai
        bourre = " " + texte_normalise + " "
        pour entree dans soi.alias_entites:
            si bourre.trouver(" " + entree["alias"] + " ") >= 0:
                si entree["fort"] == Vrai:
                    si qualifie == Vrai:
                        retourner entree["nom"]
                sinonsi entree["ambigu"] == Vrai:
                    si qualifie == Vrai:
                        retourner entree["nom"]
                    si longueur(tokens) <= 3:
                        article = Faux
                        pour art in ["un", "une", "le", "la", "les", "des", "du", "de", "mon", "ton", "son", "ce", "cet", "cette", "mes", "tes", "ses", "chaque", "plusieurs", "aucun", "aucune"]:
                            si art dans tokens:
                                article = Vrai
                        si article == Faux:
                            retourner entree["nom"]
                sinon:
                    retourner entree["nom"]
        retourner Rien

    def _fiche_paquet(soi, nom, paquet):
        lignes = []
        lignes.ajouter(nom + " — " + paquet.obtenir("description", "paquet Frython"))
        libelle = soi.statuts.obtenir(paquet.obtenir("statut", ""), paquet.obtenir("statut", ""))
        si libelle != "":
            lignes.ajouter("Statut : " + libelle + ".")
        lignes.ajouter("Installation :")
        lignes.ajouter("```bash")
        lignes.ajouter("frython --install " + nom)
        lignes.ajouter("```")
        exemple = paquet.obtenir("exemple", "")
        si exemple != "":
            lignes.ajouter("Exemple :")
            lignes.ajouter("```frython")
            lignes.ajouter(exemple)
            lignes.ajouter("```")
        retourner "\n".joindre(lignes)

    def _repondre_sujet(soi, id_sujet, entite, intention, confiance, score=Rien):
        sujet = soi.sujets_par_id.obtenir(id_sujet, Rien)
        si sujet == Rien:
            retourner Rien
        gabarit = sujet["reponse"]
        reponse = gabarit
        entite_retenue = entite
        attente_posee = Faux
        si gabarit.trouver("{entite}") >= 0:
            si entite != Rien:
                reponse = gabarit.remplacer("{entite}", entite)
                entite_retenue = entite
            sinon:
                repli = sujet.obtenir("reponse_sans_entite", Rien)
                si repli == Rien:
                    retourner Rien
                reponse = repli
                si sujet.obtenir("demande_entite", Faux) == Vrai:
                    soi.attente = "paquet"
                    soi.attente_sujet = id_sujet
                    attente_posee = Vrai
        si attente_posee == Faux:
            soi.attente = Rien
            soi.attente_sujet = Rien
        soi.sujet_courant = id_sujet
        soi.entite_courante = entite_retenue
        valeur_confiance = confiance
        si score != Rien:
            valeur_confiance = score
        retourner soi._construire(reponse, intention, valeur_confiance, id_sujet, entite_retenue, Faux, Faux)

    def _repondre_exemple(soi, nom, paquet, intention):
        soi.attente = Rien
        soi.attente_sujet = Rien
        soi.sujet_courant = Rien
        soi.entite_courante = nom
        exemple = paquet.obtenir("exemple", "")
        si exemple != "":
            reponse = "Voici un exemple vérifié pour le paquet " + nom + " :\n```frython\n" + exemple + "\n```"
            retourner soi._construire(reponse, intention, 1.0, "paquet:" + nom, nom, Faux, Faux)
        lignes = []
        lignes.ajouter("Je n'ai pas d'exemple vérifié pour le paquet " + nom + ".")
        lignes.ajouter("")
        lignes.ajouter(soi._fiche_paquet(nom, paquet))
        retourner soi._construire("\n".joindre(lignes), intention, 1.0, "paquet:" + nom, nom, Vrai, Faux)

    def _action_paquet(soi, texte):
        si soi._contient(texte, ["desinstaller", "desinstalle", "desinstallation", "retirer", "retire", "supprimer", "supprime"]):
            retourner "retirer"
        si soi._contient(texte, ["installer", "installe", "installation"]):
            retourner "installer"
        si soi._contient(texte, ["creer", "cree", "creation", "fabriquer", "construire"]):
            retourner "creer"
        si soi._contient(texte, ["mettre a jour", "mise a jour", "maj", "updater", "actualiser", "mettre a niveau"]):
            retourner "maj"
        si soi._contient(texte, ["exemple", "exemples", "montre", "montrer", "utiliser", "utilise", "utilisation", "usage"]):
            retourner "exemple"
        retourner ""

    def _designation_frya(soi, texte):
        """Vrai si le message désigne Frya (son nom ou la 2e personne)."""
        pour t dans texte.diviser():
            si t == "frya" ou t dans soi.marqueurs_personne:
                retourner Vrai
        retourner Faux

    def _appel_contexte(soi, texte):
        """Vrai si le message semble faire référence au sujet précédent."""
        tokens = texte.diviser()
        si longueur(tokens) > 0 et tokens[0] == "et":
            retourner Vrai
        pour t dans tokens:
            si t dans ["l", "le", "son", "sa", "ses", "ce", "cette", "ces", "celui", "celle", "ceux", "celles", "aussi", "encore", "autre", "autres", "pareil", "pareille"]:
                retourner Vrai
        retourner Faux

    def _repondre_entite(soi, nom, texte, intention, confiance):
        paquet = soi.paquets.obtenir(nom, Rien)
        si paquet == Rien:
            retourner Rien
        action = soi._action_paquet(texte)
        si action == "exemple":
            retourner soi._repondre_exemple(nom, paquet, intention)
        id_sujet = ACTIONS_SUJETS.obtenir(action, Rien)
        si id_sujet != Rien:
            resultat = soi._repondre_sujet(id_sujet, nom, intention, confiance)
            si resultat != Rien:
                retourner resultat
        soi.attente = Rien
        soi.attente_sujet = Rien
        soi.sujet_courant = Rien
        soi.entite_courante = nom
        retourner soi._construire(soi._fiche_paquet(nom, paquet), intention, 1.0, "paquet:" + nom, nom, Faux, Faux)

    def _contexte_actif(soi):
        retourner soi.entite_courante != Rien ou soi.sujet_courant != Rien

    def _requete_recevable(soi, texte):
        """Vrai si la requête est assez couverte ET ancrée dans le domaine.

        - couverture : part des termes utiles présents dans l'index (hors mots
          interrogatifs et verbes de demande) ;
        - ancrage : la requête nomme Frython, Frya, fryfri, « fy », un paquet,
          un exemple, ou s'adresse à Frya (tu, ton, ta...). Une question qui
          nomme un paquet exige une couverture complète (1,0).
        """
        termes = traitement_texte.mots_cles(texte)
        uniques = {}
        total = 0
        presents = 0
        non_interrogatifs = 0
        pour t dans termes:
            si (t dans uniques) == Faux:
                uniques[t] = Vrai
                si (t dans soi.mots_faibles) == Faux:
                    total += 1
                    si t dans soi.index.idf:
                        presents += 1
                        si (t dans soi.interrogatifs) == Faux:
                            non_interrogatifs += 1
        si total == 0:
            retourner Faux
        couverture = presents / (total * 1.0)
        si couverture < soi.options["couverture_min"]:
            retourner Faux
        si non_interrogatifs == 0 et total > 1:
            retourner Faux
        personne = Faux
        pour token dans texte.diviser():
            si token dans soi.marqueurs_personne:
                personne = Vrai
        produit = Faux
        exemple = Faux
        paquet = Faux
        pour t dans uniques.cles():
            si t dans soi.ancres_produit:
                produit = Vrai
            si t dans soi.ancres_exemple:
                exemple = Vrai
            si t == "paquet":
                paquet = Vrai
        si personne == Vrai ou produit == Vrai ou exemple == Vrai:
            retourner Vrai
        si paquet == Vrai:
            retourner couverture >= 0.999
        retourner Faux

    def repondre(soi, message):
        """Répond à un message et met à jour la mémoire de conversation.

        Retourne un dictionnaire : reponse, intention, confiance, source,
        entite, abstention, termine.
        """
        soi.tour += 1
        si type(message) != type(""):
            message = chaine(message)
        soi.historique.ajouter({"role": "utilisateur", "message": message})
        t_norm = traitement_texte.normaliser(message)
        # Un message vide ou minuscule (« a ») ne déclenche jamais d'action.
        si longueur(t_norm) < 3 et t_norm != "ok":
            retourner soi._construire(soi._variante("abstention"), "hors_sujet", 0.0, "abstention", Rien, Vrai, Faux)
        t_utile = soi._retirer_politesses(t_norm)
        texte_analyse = t_norm
        si longueur(t_utile) > 0 et t_utile != t_norm:
            si longueur(traitement_texte.mots_cles(t_utile)) >= 2:
                texte_analyse = t_utile
        pred = soi.classifieur.predire(texte_analyse)
        intention = pred["classe"]
        confiance = pred["confiance"]
        si longueur(t_utile) == 0:
            t_utile = t_norm
        mots_utiles = traitement_texte.mots_cles(t_utile)
        entite_directe = soi._trouver_entite(t_utile)
        seuil_intention = soi.options["seuil_intention"]

        # 1. Réponse attendue : nom d'un paquet après une question générique.
        si soi.attente == "paquet":
            si entite_directe != Rien:
                id_sujet = soi.attente_sujet
                soi.attente = Rien
                soi.attente_sujet = Rien
                resultat = soi._repondre_sujet(id_sujet, entite_directe, intention, confiance)
                si resultat != Rien:
                    retourner resultat
            si intention == "annulation":
                soi.attente = Rien
                soi.attente_sujet = Rien
                retourner soi._construire(soi._variante("annulation"), intention, confiance, "intention:annulation", Rien, Faux, Faux)
            si intention == "au_revoir" et confiance >= seuil_intention:
                soi.attente = Rien
                soi.attente_sujet = Rien
                soi.sujet_courant = Rien
                soi.entite_courante = Rien
                retourner soi._construire(soi._variante("au_revoir"), intention, confiance, "intention:au_revoir", Rien, Faux, Vrai)
            si intention == "salutation" et confiance >= seuil_intention:
                retourner soi._construire(soi._variante("salutation"), intention, confiance, "intention:salutation", Rien, Faux, Faux)
            si intention == "remerciement" et confiance >= seuil_intention:
                soi.attente = Rien
                soi.attente_sujet = Rien
                retourner soi._construire(soi._variante("remerciement"), intention, confiance, "intention:remerciement", Rien, Faux, Faux)
            si intention != "question" et longueur(mots_utiles) <= 3:
                reponse = "Je n'ai pas reconnu de paquet dans votre réponse. Donnez-moi le nom d'un paquet (par exemple geometrie ou dates), ou dites « annuler »."
                retourner soi._construire(reponse, intention, confiance, "attente", Rien, Vrai, Faux)
            soi.attente = Rien
            soi.attente_sujet = Rien

        # 2. Intentions de conversation (hors question, suivi et hors-sujet).
        intention_conviviale = intention == "salutation" ou intention == "etat" ou intention == "remerciement" ou intention == "mecontentement" ou intention == "au_revoir"
        if intention == "confirmation" ou intention == "annulation":
            si longueur(t_norm.diviser()) <= 3:
                intention_conviviale = Vrai
        si intention_conviviale == Vrai et confiance >= seuil_intention:
            soi.attente = Rien
            soi.attente_sujet = Rien
            termine = intention == "au_revoir"
            si termine == Vrai:
                soi.sujet_courant = Rien
                soi.entite_courante = Rien
            retourner soi._construire(soi._variante(intention), intention, confiance, "intention:" + intention, Rien, Faux, termine)

        # 3. Paquet nommé directement dans le message.
        si entite_directe != Rien:
            resultat = soi._repondre_entite(entite_directe, t_utile, intention, confiance)
            si resultat != Rien:
                retourner resultat

        # Contexte de conversation : relance sur le paquet ou le sujet en cours.
        contexte = soi._contexte_actif()
        utiliser_contexte = Faux
        si contexte == Vrai:
            si intention == "suivi" ou soi._appel_contexte(t_utile) == Vrai:
                utiliser_contexte = Vrai

        # 4. Recherche du sujet vérifié le plus proche.
        seuil_faq = soi.options["seuil_faq"]
        resultats = soi.index.rechercher(t_utile, 3)
        meilleur_indice = -1
        meilleur_score = 0.0
        si longueur(resultats) > 0:
            meilleur_indice = resultats[0]["indice"]
            meilleur_score = resultats[0]["score"]
        # Lever deux ambiguïtés vérifiées : « Qui t'a créée ? » parle de Frya,
        # une question qui nomme Frython vise la fiche Frython.
        si meilleur_indice >= 0:
            id_top = soi.ids_sujets[meilleur_indice]
            si (id_top == "frython_auteur" ou id_top == "frython_paquet_creer") et soi._designation_frya(t_utile) == Vrai:
                pour r dans resultats:
                    si soi.ids_sujets[r["indice"]] == "frya_creation":
                        meilleur_indice = r["indice"]
                        meilleur_score = r["score"]
            si id_top == "frya_version" et (" frython " dans (" " + t_utile + " ")) == Vrai:
                pour r dans resultats:
                    si soi.ids_sujets[r["indice"]] == "frython_version":
                        meilleur_indice = r["indice"]
                        meilleur_score = r["score"]
        # En relance contextuelle, le contexte tient lieu d'ancrage ; sinon la
        # requête doit être couverte ET ancrée dans le domaine.
        if meilleur_indice >= 0 et meilleur_score >= seuil_faq et (utiliser_contexte == Vrai ou soi._requete_recevable(t_utile) == Vrai):
            id_sujet = soi.ids_sujets[meilleur_indice]
            si id_sujet == "frya_hors_domaine":
                soi.attente = Rien
                soi.attente_sujet = Rien
                soi.sujet_courant = Rien
                soi.entite_courante = Rien
                sujet_refus = soi.sujets_par_id.obtenir("frya_hors_domaine", Rien)
                si sujet_refus != Rien:
                    retourner soi._construire(sujet_refus["reponse"], intention, confiance, "frya_hors_domaine", Rien, Vrai, Faux)
            # Relance « et un exemple ? » : on donne l'exemple du paquet en cours.
            si id_sujet == "frya_exemple_general" et soi.entite_courante != Rien:
                paquet = soi.paquets.obtenir(soi.entite_courante, Rien)
                si paquet != Rien:
                    retourner soi._repondre_exemple(soi.entite_courante, paquet, intention)
            entite_contexte = Rien
            si utiliser_contexte == Vrai et soi.entite_courante != Rien:
                entite_contexte = soi.entite_courante
            resultat = soi._repondre_sujet(id_sujet, entite_contexte, intention, confiance, meilleur_score)
            si resultat != Rien:
                retourner resultat

        # 5. Hors-sujet clair, suivi sans réponse, ou abstention.
        si intention == "hors_sujet" et confiance >= soi.options["seuil_hors_sujet"]:
            soi.sujet_courant = Rien
            soi.entite_courante = Rien
            soi.attente = Rien
            soi.attente_sujet = Rien
            retourner soi._construire(soi._variante("hors_sujet"), intention, confiance, "intention:hors_sujet", Rien, Vrai, Faux)
        si intention == "suivi":
            cle = "abstention_suivi"
            si soi.reponses.obtenir(cle, Rien) == Rien:
                cle = "abstention"
            retourner soi._construire(soi._variante(cle), intention, confiance, "abstention", Rien, Vrai, Faux)
        retourner soi._construire(soi._variante("abstention"), intention, confiance, "abstention", Rien, Vrai, Faux)
