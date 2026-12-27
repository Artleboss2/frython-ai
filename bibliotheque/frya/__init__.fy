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

importer fichiers
importer traitement_texte, recherche_texte, classification_texte, donnees_json

VERSION = "1.1.0"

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
# Termes (radicaux) propres au projet frython-ai : entraînement du modèle,
# Google Colab. Un terme seul ne suffit pas (« entraînement sportif », « prix
# de Google Colab ») : il doit être accompagné d'un mot du domaine.
ANCRES_DOMAINE = [
    {"ancre": "entrain", "compagnons": ["model", "frya", "frython", "colab"]},
    {"ancre": "colab", "compagnons": ["entrain", "model", "frya", "frython"]}
]
# Expressions propres aux options et à l'aide en ligne de commande.
ANCRES_PHRASES = [
    "options en ligne de commande", "option en ligne de commande",
    "options de la ligne de commande", "option de la ligne de commande",
    "aide en ligne de commande"
]
# Marqueurs de la 2e personne : le message s'adresse à Frya.
MARQUEURS_PERSONNE = ["tu", "t", "te", "ton", "ta", "tes", "toi", "vous", "votre", "vos"]


def _options_par_defaut():
    retourner {
        "seuil_intention": 0.60,
        "seuil_faq": 0.30,
        "seuil_hors_sujet": 0.55,
        "couverture_min": 0.55,
        "variantes": Vrai,
        # Thésaurus facultatif : voisins sémantiques pour étendre la requête.
        "thesaurus": "modele/thesaurus.json",
        "poids_expansion": 0.5,
        # Une réponse trouvée seulement grâce au thésaurus doit dépasser le
        # seuil normal de cette marge, pour rester fiable.
        "marge_expansion": 0.08,
        # Base documentaire facultative : documentation officielle vérifiée.
        "base_documentaire": "donnees/base_documentaire.json",
        "seuil_doc": 0.32,
        "couverture_doc_min": 0.55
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
        soi.ancres_domaine = ANCRES_DOMAINE.copier()
        soi.ancres_phrases = ANCRES_PHRASES.copier()
        soi.marqueurs_personne = {}
        pour mot dans MARQUEURS_PERSONNE:
            soi.marqueurs_personne[mot] = Vrai
        # Mots qu'on n'étend jamais avec le thésaurus.
        soi.sans_expansion = {}
        pour mot dans ANCRES_PRODUIT:
            soi.sans_expansion[mot] = Vrai
        pour mot dans ["paquet", "paquets", "exemple", "exemples"]:
            soi.sans_expansion[mot] = Vrai
        pour mot dans INTERROGATIFS:
            soi.sans_expansion[mot] = Vrai
        pour mot dans MOTS_FAIBLES:
            soi.sans_expansion[mot] = Vrai
        soi.thesaurus = {}
        soi._charger_thesaurus()
        soi.base_doc_chargee = Faux
        soi.base_doc_indisponible = Faux
        soi.passages_doc = []
        soi.index_doc = Rien
        soi.reinitialiser()

    def reinitialiser(soi):
        """Efface la mémoire de conversation (historique et contexte)."""
        soi.historique = []
        soi.sujet_courant = Rien
        soi.entite_courante = Rien
        soi.attente = Rien
        soi.attente_sujet = Rien
        soi.tour = 0
        soi.refus_recent = Faux

    def _charger_thesaurus(soi):
        """Charge modele/thesaurus.json s'il existe (sinon : aucun effet)."""
        chemin = soi.options["thesaurus"]
        si type(chemin) != type("") ou chemin == "":
            retourner
        si fichiers.existe(chemin) == Faux:
            retourner
        essayer:
            donnees = donnees_json.analyser(fichiers.lire_texte(chemin))
        sauf Erreur comme e:
            retourner
        si type(donnees) != type({}):
            retourner
        si donnees.obtenir("format", "") != "frython-ai/thesaurus":
            retourner
        mots = donnees.obtenir("mots", {})
        si type(mots) == type({}):
            soi.thesaurus = mots

    def _ponderations(soi, texte):
        """Poids de requête : termes d'origine à 1,0 + voisins du thésaurus."""
        ponderes = {}
        pour t dans traitement_texte.mots_cles(texte):
            si (t dans ponderes) == Faux:
                ponderes[t] = 1.0
        ajoutes = 0
        si longueur(soi.thesaurus) > 0:
            pour mot dans traitement_texte.sans_mots_vides(traitement_texte.mots(texte)):
                si mot dans soi.sans_expansion:
                    continuer
                voisins = soi.thesaurus.obtenir(mot, [])
                pour voisin dans voisins:
                    r = traitement_texte.racine(voisin)
                    si longueur(r) >= 2 et (r dans ponderes) == Faux:
                        ponderes[r] = soi.options["poids_expansion"]
                        ajoutes += 1
        si ajoutes == 0:
            retourner Rien
        retourner ponderes

    def _rechercher_etendu(soi, texte, index, nombre):
        """Recherche TF-IDF étendue par le thésaurus (Rien si aucune expansion)."""
        ponderes = soi._ponderations(texte)
        si ponderes == Rien:
            retourner Rien
        retourner index.rechercher_pondere(ponderes, nombre)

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

    def _requete_recevable(soi, texte, index=Rien, couverture_min=Rien):
        """Vrai si la requête est assez couverte ET ancrée dans le domaine.

        - couverture : part des termes utiles présents dans l'index (hors mots
          interrogatifs et verbes de demande) ;
        - ancrage : la requête nomme Frython, Frya, fryfri, « fy », un paquet,
          un exemple, parle d'entraînement ou de Colab, ou s'adresse à Frya
          (tu, ton, ta...). Deux ancrages exigent une couverture complète
          (1,0) : le mot « paquet » seul, et les expressions « options en
          ligne de commande » et « aide en ligne de commande ».

        index et couverture_min permettent d'appliquer la même garde à un
        autre index (base documentaire).
        """
        index_cible = soi.index
        si index != Rien:
            index_cible = index
        couv_min = soi.options["couverture_min"]
        si couverture_min != Rien:
            couv_min = couverture_min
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
                    si t dans index_cible.idf:
                        presents += 1
                        si (t dans soi.interrogatifs) == Faux:
                            non_interrogatifs += 1
        si total == 0:
            retourner Faux
        couverture = presents / (total * 1.0)
        si couverture < couv_min:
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
        domaine = Faux
        pour regle dans soi.ancres_domaine:
            si regle["ancre"] dans uniques:
                pour compagnon dans regle["compagnons"]:
                    si compagnon dans uniques:
                        domaine = Vrai
        phrase = Faux
        bourre = " " + texte + " "
        pour expression dans soi.ancres_phrases:
            si bourre.trouver(" " + expression + " ") >= 0:
                phrase = Vrai
        si personne == Vrai ou produit == Vrai ou exemple == Vrai ou domaine == Vrai:
            retourner Vrai
        si paquet == Vrai ou phrase == Vrai:
            retourner couverture >= 0.999
        retourner Faux

    def _charger_documentation(soi):
        """Charge la base documentaire vérifiée au premier besoin."""
        si soi.base_doc_chargee == Vrai ou soi.base_doc_indisponible == Vrai:
            retourner
        soi.base_doc_chargee = Vrai
        chemin = soi.options["base_documentaire"]
        si type(chemin) != type("") ou chemin == "":
            soi.base_doc_indisponible = Vrai
            retourner
        si fichiers.existe(chemin) == Faux:
            soi.base_doc_indisponible = Vrai
            retourner
        essayer:
            donnees = donnees_json.analyser(fichiers.lire_texte(chemin))
        sauf Erreur comme e:
            soi.base_doc_indisponible = Vrai
            retourner
        si type(donnees) != type({}):
            soi.base_doc_indisponible = Vrai
            retourner
        passages = donnees.obtenir("passages", [])
        si type(passages) != type([]) ou longueur(passages) == 0:
            soi.base_doc_indisponible = Vrai
            retourner
        # Index sur le titre, les questions générées et les mots-clés : plus
        # précis que le texte complet pour retrouver le bon passage.
        documents = []
        pour passage dans passages:
            morceaux = []
            morceaux.ajouter(passage.obtenir("titre", ""))
            pour q dans passage.obtenir("questions", []):
                morceaux.ajouter(q)
            pour mc dans passage.obtenir("mots_cles", []):
                morceaux.ajouter(mc)
            documents.ajouter(" ".joindre(morceaux))
        soi.passages_doc = passages
        soi.index_doc = recherche_texte.IndexTFIDF(documents)

    def _repondre_documentation(soi, texte, intention, confiance):
        """Répond avec un passage vérifié de la documentation officielle."""
        soi._charger_documentation()
        si soi.base_doc_indisponible == Vrai ou soi.index_doc == Rien:
            retourner Rien
        si soi._requete_recevable(texte, soi.index_doc, soi.options["couverture_doc_min"]) == Faux:
            retourner Rien
        seuil_doc = soi.options["seuil_doc"]
        resultats = soi.index_doc.rechercher(texte, 1)
        accepte = (longueur(resultats) > 0 et resultats[0]["score"] >= seuil_doc)
        si accepte == Faux:
            resultats = soi._rechercher_etendu(texte, soi.index_doc, 1)
            seuil_etendu = seuil_doc + soi.options["marge_expansion"]
            si resultats == Rien ou longueur(resultats) == 0 ou resultats[0]["score"] < seuil_etendu:
                retourner Rien
        meilleur = resultats[0]
        passage = soi.passages_doc[meilleur["indice"]]
        contenu = passage.obtenir("texte", "")
        si contenu == "":
            retourner Rien
        titre = passage.obtenir("titre", "Documentation Frython")
        source_doc = passage.obtenir("source", "frython/documentation.md")
        reponse = "D'après la documentation Frython (" + source_doc + " — « " + titre + " ») :\n" + contenu
        identifiant = passage.obtenir("id", "doc")
        retourner soi._construire(reponse, intention, meilleur["score"], "doc:" + identifiant, Rien, Faux, Faux)

    def repondre(soi, message):
        """Répond à un message et met à jour la mémoire de conversation.

        Retourne un dictionnaire : reponse, intention, confiance, source,
        entite, abstention, termine.
        """
        soi.tour += 1
        refus_avant = soi.refus_recent
        soi.refus_recent = Faux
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

        # 4. Recherche du sujet vérifié le plus proche. Le thésaurus n'est
        # essayé qu'en secours, si la recherche directe ne donne rien de sûr :
        # il peut ainsi trouver un sujet de plus sans dégrader les réponses.
        seuil_faq = soi.options["seuil_faq"]
        resultats = soi.index.rechercher(t_utile, 3)
        base_acceptee = (longueur(resultats) > 0 et resultats[0]["score"] >= seuil_faq)
        si base_acceptee == Faux:
            etendus = soi._rechercher_etendu(t_utile, soi.index, 3)
            si etendus != Rien et longueur(etendus) > 0:
                seuil_etendu = seuil_faq + soi.options["marge_expansion"]
                si etendus[0]["score"] >= seuil_etendu:
                    resultats = etendus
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
        # requête doit être couverte ET ancrée dans le domaine. Après un refus,
        # le contexte ne sert qu'au paquet en cours (action ou exemple) :
        # « Et sa version ? » ne doit pas rouvrir un autre sujet.
        id_sujet = ""
        si meilleur_indice >= 0:
            id_sujet = soi.ids_sujets[meilleur_indice]
        contexte_accepte = utiliser_contexte
        si utiliser_contexte == Vrai et refus_avant == Vrai:
            si id_sujet.commencer_par("frython_paquet_") == Faux et id_sujet != "frya_exemple_general":
                contexte_accepte = Faux
        if meilleur_indice >= 0 et meilleur_score >= seuil_faq et (contexte_accepte == Vrai ou soi._requete_recevable(t_utile) == Vrai):
            si id_sujet == "frya_hors_domaine":
                soi.attente = Rien
                soi.attente_sujet = Rien
                soi.refus_recent = Vrai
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

        # 4 bis. Base documentaire vérifiée (hors relance contextuelle).
        si utiliser_contexte == Faux:
            resultat_doc = soi._repondre_documentation(t_utile, intention, confiance)
            si resultat_doc != Rien:
                retourner resultat_doc

        # 5. Hors-sujet clair, suivi sans réponse, ou abstention.
        # Un refus n'efface pas le paquet ni le sujet en cours : l'utilisateur
        # peut revenir au sujet précédent (« Et comment le désinstaller ? »).
        soi.refus_recent = Vrai
        si intention == "hors_sujet" et confiance >= soi.options["seuil_hors_sujet"]:
            soi.attente = Rien
            soi.attente_sujet = Rien
            retourner soi._construire(soi._variante("hors_sujet"), intention, confiance, "intention:hors_sujet", Rien, Vrai, Faux)
        si intention == "suivi":
            cle = "abstention_suivi"
            si soi.reponses.obtenir(cle, Rien) == Rien:
                cle = "abstention"
            retourner soi._construire(soi._variante(cle), intention, confiance, "abstention", Rien, Vrai, Faux)
        retourner soi._construire(soi._variante("abstention"), intention, confiance, "abstention", Rien, Vrai, Faux)
