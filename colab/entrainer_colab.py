# -*- coding: utf-8 -*-
"""Entraîne les modèles de Frya sur Google Colab (GPU) ou sur le PC (CPU).

Usage (depuis la racine du dépôt) :
    python colab/entrainer_colab.py --device auto --sortie colab_resultats
    python colab/entrainer_colab.py --device cpu --rapide

Le script lit la grande base construite par les outils :
    donnees/grande_base.json   (passages + intentions augmentées)
    donnees/intentions.json    (secours si la grande base est absente)
    donnees/evaluation.json    (contrôle seule : aucune phrase d'évaluation n'entre à l'entraînement)

Il produit dans le dossier de sortie :
    1. intentions.json  — classifieur d'intentions au format Frython
       (frython-ai/classifieur-texte, version 1), lisible par classification_texte.charger ;
    2. thesaurus.json   — voisins sémantiques (word2vec skip-gram) pour étendre les
       requêtes de Frya (format frython-ai/thesaurus, version 1) ;
    3. rapport_entrainement_colab.json — rapport lisible (données, options, durées, tailles).

Aucun fait n'est appris : les réponses viennent toujours de la base vérifiée. Le GPU
sert uniquement à entraîner plus vite et sur plus d'exemples.
"""
import argparse
import json
import math
import random
import sys
import time
from collections import Counter
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))
from texte_fr import MOTS_VIDES, caracteristiques, mots, normaliser, racine  # noqa: E402

DATE_MAJ = "2026-12-26"
INTERROGATIFS = {
    "comment", "pourquoi", "quand", "quel", "quelle", "quels", "quelles", "combien",
    "lequel", "laquelle", "lesquels", "lesquelles", "quoi", "qui", "ou",
}


def journal(*messages):
    print(" ".join(str(m) for m in messages), flush=True)


def charger_json(chemin, defaut=None):
    chemin = Path(chemin)
    if not chemin.exists():
        return defaut
    return json.loads(chemin.read_text(encoding="utf-8"))


def ecrire_json(chemin, donnees, compact=True):
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    if compact:
        texte = json.dumps(donnees, ensure_ascii=False, separators=(",", ":"))
    else:
        texte = json.dumps(donnees, ensure_ascii=False, indent=2)
    chemin.write_text(texte + "\n", encoding="utf-8")
    return chemin.stat().st_size


def arrondir4(valeur):
    resultat = round(float(valeur), 4)
    if resultat == 0.0:
        resultat = 0.0
    return resultat


# ---------------------------------------------------------------------------
# 1. Classifieur d'intentions (régression logistique multinomiale, PyTorch)
# ---------------------------------------------------------------------------

def entrainer_classifieur(torch, F, exemples, classes, options, device):
    """Entraîne une régression logistique multinomiale creuse.

    exemples : liste de (texte, intention).
    Retourne un dictionnaire contenant vocabulaire, poids [classes][vocab], biais.
    """
    radicaux = options["radicaux"]
    bigrammes = options["bigrammes"]
    sans_vides = options["sans_mots_vides"]

    textes = [texte for texte, _ in exemples]
    etiquettes = [intention for _, intention in exemples]
    classe_vers_indice = {nom: i for i, nom in enumerate(classes)}

    caracteristiques_exemples = [
        caracteristiques(texte, radicaux=radicaux, bigrammes=bigrammes, sans_vides=sans_vides)
        for texte in textes
    ]
    comptes = Counter(c for liste in caracteristiques_exemples for c in liste)
    frequence_min = options["frequence_min"]
    candidats = [(c, n) for c, n in comptes.items() if n >= frequence_min]
    candidats.sort(key=lambda x: (-x[1], x[0]))
    plafond = options["max_caracteristiques"]
    if plafond > 0:
        candidats = candidats[:plafond]
    vocabulaire = sorted(c for c, _ in candidats)
    index = {c: i for i, c in enumerate(vocabulaire)}
    if not vocabulaire:
        raise SystemExit("Erreur : vocabulaire vide pour le classifieur d'intentions")

    ids = []
    cibles = []
    ignores = 0
    for liste, etiquette in zip(caracteristiques_exemples, etiquettes):
        indices = sorted({index[c] for c in liste if c in index})
        if not indices:
            ignores += 1
            continue
        ids.append(indices)
        cibles.append(classe_vers_indice[etiquette])

    nb_classes = len(classes)
    nb_caracteristiques = len(vocabulaire)
    graine = options["graine"]
    torch.manual_seed(graine)
    random.seed(graine)

    def entrainer_boucle(liste_ids, liste_cibles, epochs):
        poids = torch.zeros(nb_caracteristiques, nb_classes, device=device, requires_grad=True)
        biais = torch.zeros(nb_classes, device=device, requires_grad=True)
        optimiseur = torch.optim.Adam([poids, biais], lr=options["taux"], weight_decay=options["l2"])
        ordre = list(range(len(liste_ids)))
        pertes = []
        for _ in range(epochs):
            random.shuffle(ordre)
            perte_epoch = 0.0
            nb_lots = 0
            for debut in range(0, len(ordre), options["lot"]):
                lot = ordre[debut:debut + options["lot"]]
                plats = []
                decalages = []
                cibles_lot = []
                for position in lot:
                    decalages.append(len(plats))
                    plats.extend(liste_ids[position])
                    cibles_lot.append(liste_cibles[position])
                plats_t = torch.tensor(plats, dtype=torch.long, device=device)
                decalages_t = torch.tensor(decalages, dtype=torch.long, device=device)
                cibles_t = torch.tensor(cibles_lot, dtype=torch.long, device=device)
                sacs = F.embedding_bag(plats_t, poids, decalages_t, mode="sum")
                logits = sacs + biais
                perte = F.cross_entropy(logits, cibles_t)
                optimiseur.zero_grad()
                perte.backward()
                optimiseur.step()
                perte_epoch += float(perte.detach())
                nb_lots += 1
            pertes.append(perte_epoch / max(1, nb_lots))
        return poids.detach(), biais.detach(), pertes

    def exactitude(poids, biais, liste_exemples):
        correctes = 0
        for texte, etiquette in liste_exemples:
            feats = caracteristiques(texte, radicaux=radicaux, bigrammes=bigrammes, sans_vides=sans_vides)
            indices = sorted({index[c] for c in feats if c in index})
            if not indices:
                continue
            scores = poids[indices].sum(0) + biais
            if classes[int(scores.argmax())] == etiquette:
                correctes += 1
        return correctes

    # Validation interne : 15 % des exemples, tenus à part du modèle de contrôle.
    proportion = options["proportion_validation"]
    graine_validation = options["graine_validation"]
    par_classe = {nom: [] for nom in classes}
    for exemple in exemples:
        par_classe[exemple[1]].append(exemple)
    melange = random.Random(graine_validation)
    entrainement = []
    validation = []
    for nom in classes:
        liste = par_classe[nom]
        melange.shuffle(liste)
        nb_val = int(round(len(liste) * proportion))
        if len(liste) >= 4 and nb_val == 0:
            nb_val = 1
        validation.extend(liste[:nb_val])
        entrainement.extend(liste[nb_val:])

    # Modèle de contrôle (entraînement sur 85 %, évaluation sur 15 %).
    map_index = dict(index)
    ids_entrainement = []
    cibles_entrainement = []
    for texte, etiquette in entrainement:
        feats = caracteristiques(texte, radicaux=radicaux, bigrammes=bigrammes, sans_vides=sans_vides)
        indices = sorted({map_index[c] for c in feats if c in map_index})
        if indices:
            ids_entrainement.append(indices)
            cibles_entrainement.append(classe_vers_indice[etiquette])
    poids_val, biais_val, _ = entrainer_boucle(ids_entrainement, cibles_entrainement, options["iterations"])
    correctes_val = exactitude(poids_val, biais_val, validation)

    # Modèle final entraîné sur 100 % des exemples.
    poids_final, biais_final, pertes = entrainer_boucle(ids, cibles, options["iterations"])
    correctes_final = exactitude(poids_final, biais_final, exemples)

    poids_liste = []
    poids_cpu = poids_final.t().cpu()
    for c in range(nb_classes):
        poids_liste.append([arrondir4(v) for v in poids_cpu[c].tolist()])
    biais_liste = [arrondir4(v) for v in biais_final.cpu().tolist()]

    modele = {
        "format": "frython-ai/classifieur-texte",
        "version": 1,
        "options": {
            "iterations": options["iterations"],
            "taux": options["taux"],
            "l2": options["l2"],
            "graine": options["graine"],
            "frequence_min": options["frequence_min"],
            "radicaux": radicaux,
            "bigrammes": bigrammes,
            "sans_mots_vides": sans_vides,
        },
        "classes": list(classes),
        "vocabulaire": vocabulaire,
        "poids": poids_liste,
        "biais": biais_liste,
        "nb_exemples": len(ids),
        "perte_finale": arrondir4(pertes[-1]) if pertes else 0.0,
    }
    rapport = {
        "exemples": len(exemples),
        "exemples_utilises": len(ids),
        "exemples_ignores": ignores,
        "classes": len(classes),
        "caracteristiques": nb_caracteristiques,
        "vocabulaire": len(vocabulaire),
        "validation_interne": {
            "proportion_test": proportion,
            "graine": graine_validation,
            "total": len(validation),
            "correctes": correctes_val,
            "exactitude": arrondir4(correctes_val / float(max(1, len(validation)))),
        },
        "entrainement_final": {
            "total": len(exemples),
            "correctes": correctes_final,
            "exactitude": arrondir4(correctes_final / float(max(1, len(exemples)))),
            "perte_initiale": arrondir4(pertes[0]) if pertes else 0.0,
            "perte_finale": arrondir4(pertes[-1]) if pertes else 0.0,
        },
    }
    return modele, rapport


# ---------------------------------------------------------------------------
# 2. Thésaurus par word2vec skip-gram (negative sampling)
# ---------------------------------------------------------------------------

def entrainer_thesaurus(torch, F, passages, options, device):
    """Entraîne des plongements de mots et garde les meilleurs voisins."""
    arret = set(MOTS_VIDES)
    tokens = []
    for passage in passages:
        for t in mots(passage.get("titre", "") + " " + passage.get("texte", "")):
            if len(t) >= 3 and t not in arret and not t.isdigit():
                tokens.append(t)
    if len(tokens) < 500:
        raise SystemExit("Erreur : corpus trop petit pour le thésaurus (%d mots)" % len(tokens))
    comptes = Counter(tokens)
    vocabulaire = [w for w, _ in sorted(comptes.items(), key=lambda x: (-x[1], x[0]))
                   if comptes[w] >= options["frequence_min"]][:options["vocabulaire_max"]]
    index = {w: i for i, w in enumerate(vocabulaire)}
    ids = [index[t] for t in tokens if t in index]
    nb_mots = len(vocabulaire)
    dim = options["dimension"]
    graine = options["graine"]
    torch.manual_seed(graine)
    random.seed(graine)

    frequences = torch.tensor([comptes[w] for w in vocabulaire], dtype=torch.float, device=device)
    probabilites = (frequences / frequences.sum()) ** 0.75
    total = float(len(ids))
    # Sous-échantillonnage des mots très fréquents (comme word2vec).
    seuil = 1e-4
    garde = [min(1.0, (math.sqrt(comptes[w] / total / seuil) + 1.0) * (seuil / (comptes[w] / total)))
             for w in vocabulaire]

    entrees = torch.nn.Parameter((torch.rand(nb_mots, dim, device=device) - 0.5) / dim)
    contextes = torch.nn.Parameter(torch.zeros(nb_mots, dim, device=device))
    optimiseur = torch.optim.Adam([entrees, contextes], lr=options["taux"])
    fenetre = options["fenetre"]
    negatifs = options["negatifs"]
    pertes = []

    for _ in range(options["epochs"]):
        paires = []
        for i in range(len(ids)):
            centre = ids[i]
            if random.random() > garde[centre]:
                continue
            w = random.randint(1, fenetre)
            debut = max(0, i - w)
            fin = min(len(ids), i + w + 1)
            for j in range(debut, fin):
                if j != i:
                    paires.append((centre, ids[j]))
        random.shuffle(paires)
        perte_epoch = 0.0
        nb_lots = 0
        for debut in range(0, len(paires), options["lot"]):
            lot = paires[debut:debut + options["lot"]]
            centres_t = torch.tensor([x for x, _ in lot], dtype=torch.long, device=device)
            positifs_t = torch.tensor([y for _, y in lot], dtype=torch.long, device=device)
            echantillons = torch.multinomial(probabilites, len(lot) * negatifs, replacement=True)
            echantillons = echantillons.view(len(lot), negatifs)
            u = entrees[centres_t]
            v_pos = contextes[positifs_t]
            v_neg = contextes[echantillons]
            score_pos = (u * v_pos).sum(1)
            score_neg = torch.bmm(v_neg, u.unsqueeze(2)).squeeze(2)
            perte = -F.logsigmoid(score_pos).mean() - F.logsigmoid(-score_neg).mean()
            optimiseur.zero_grad()
            perte.backward()
            optimiseur.step()
            perte_epoch += float(perte.detach())
            nb_lots += 1
        pertes.append(perte_epoch / max(1, nb_lots))

    vecteurs = entrees.detach()
    vecteurs = vecteurs / vecteurs.norm(dim=1, keepdim=True).clamp(min=1e-9)
    # Candidats : mots assez longs, hors interrogatifs, les plus fréquents.
    candidats = []
    for i, mot in enumerate(vocabulaire):
        if len(mot) >= 4 and mot not in INTERROGATIFS:
            candidats.append(i)
    candidats = candidats[:options["mots_max"]]
    voisins_max = options["voisins"]
    similarite_min = options["similarite_min"]
    liens = {}
    total_liens = 0
    for i in candidats:
        mot = vocabulaire[i]
        sims = vecteurs @ vecteurs[i]
        sims[i] = -1.0
        valeurs, indices = torch.topk(sims, min(voisins_max * 4, nb_mots))
        choisis = []
        radicaux_vus = {racine(mot)}
        for valeur, indice in zip(valeurs.tolist(), indices.tolist()):
            if valeur < similarite_min or len(choisis) >= voisins_max:
                break
            autre = vocabulaire[indice]
            if len(autre) < 3 or autre in INTERROGATIFS:
                continue
            r = racine(autre)
            if r in radicaux_vus:
                continue
            radicaux_vus.add(r)
            choisis.append(autre)
        if choisis:
            liens[mot] = choisis
            total_liens += len(choisis)

    thesaurus = {
        "format": "frython-ai/thesaurus",
        "version": 1,
        "date_maj": DATE_MAJ,
        "dimension": dim,
        "fenetre": fenetre,
        "vocabulaire": nb_mots,
        "similarite_min": similarite_min,
        "mots": liens,
    }
    rapport = {
        "corpus_mots": len(ids),
        "vocabulaire": nb_mots,
        "dimension": dim,
        "fenetre": fenetre,
        "negatifs": negatifs,
        "epochs": options["epochs"],
        "perte_initiale": arrondir4(pertes[0]) if pertes else 0.0,
        "perte_finale": arrondir4(pertes[-1]) if pertes else 0.0,
        "mots_avec_voisins": len(liens),
        "liens": total_liens,
    }
    return thesaurus, rapport


# ---------------------------------------------------------------------------
# Programme principal
# ---------------------------------------------------------------------------

def main():
    parseur = argparse.ArgumentParser(description="Entraîne Frya sur Colab (GPU) ou sur le PC (CPU).")
    parseur.add_argument("--base", default=str(RACINE / "donnees" / "grande_base.json"))
    parseur.add_argument("--intentions", default=str(RACINE / "donnees" / "intentions.json"))
    parseur.add_argument("--evaluation", default=str(RACINE / "donnees" / "evaluation.json"))
    parseur.add_argument("--sortie", default=str(RACINE / "colab_resultats"))
    parseur.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"])
    parseur.add_argument("--epochs", type=int, default=30)
    parseur.add_argument("--taux", type=float, default=0.05)
    parseur.add_argument("--l2", type=float, default=0.0001)
    parseur.add_argument("--lot", type=int, default=256)
    parseur.add_argument("--max-caracteristiques", type=int, default=3000)
    parseur.add_argument("--graine", type=int, default=42)
    parseur.add_argument("--thesaurus-epochs", type=int, default=10)
    parseur.add_argument("--thesaurus-dim", type=int, default=64)
    parseur.add_argument("--thesaurus-fenetre", type=int, default=4)
    parseur.add_argument("--thesaurus-mots", type=int, default=1500)
    parseur.add_argument("--thesaurus-voisins", type=int, default=3)
    parseur.add_argument("--similarite-min", type=float, default=0.55)
    parseur.add_argument("--sans-intentions", action="store_true")
    parseur.add_argument("--sans-thesaurus", action="store_true")
    parseur.add_argument("--rapide", action="store_true", help="réglages courts pour un essai")
    arguments = parseur.parse_args()

    try:
        import torch
        import torch.nn.functional as F
    except ImportError:
        raise SystemExit("Erreur : PyTorch est introuvable. Installez-le avec : pip install torch")

    if arguments.rapide:
        arguments.epochs = min(arguments.epochs, 12)
        arguments.thesaurus_epochs = min(arguments.thesaurus_epochs, 3)

    if arguments.device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("Erreur : --device cuda demandé, mais aucun GPU CUDA n'est disponible.")
    if arguments.device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    else:
        device = arguments.device
    device_torch = torch.device(device)
    if device == "cuda":
        torch.cuda.manual_seed(arguments.graine)
    journal("=== Entraînement Colab de Frya ===")
    journal("Appareil : %s | PyTorch %s" % (device, torch.__version__))
    if device == "cuda":
        journal("GPU :", torch.cuda.get_device_name(0))

    sortie = Path(arguments.sortie)
    sortie.mkdir(parents=True, exist_ok=True)
    debut = time.time()
    rapport = {
        "frya_date": DATE_MAJ,
        "appareil": device,
        "torch": torch.__version__,
        "options": vars(arguments).copy(),
    }

    base = charger_json(arguments.base)
    evaluation = charger_json(arguments.evaluation, {}) or {}
    textes_evaluation = {normaliser(cas["texte"]) for cas in evaluation.get("intentions", []) if "texte" in cas}

    # --- Intentions ---
    if not arguments.sans_intentions:
        if base and base.get("intentions"):
            intentions = base["intentions"]
            source_intentions = arguments.base
            augmentees = True
        else:
            intentions = (charger_json(arguments.intentions, {}) or {}).get("intentions", {})
            source_intentions = arguments.intentions
            augmentees = False
        if not intentions:
            raise SystemExit("Erreur : aucune intention d'entraînement trouvée.")
        classes = sorted(intentions.keys())
        exemples = []
        vus = set()
        ecartes_eval = 0
        for intention in classes:
            for phrase in intentions[intention]:
                cle = normaliser(phrase)
                if cle in textes_evaluation:
                    ecartes_eval += 1
                    continue
                if cle in vus:
                    continue
                vus.add(cle)
                exemples.append((phrase, intention))
        journal("Intentions : %d exemples, %d classes (source : %s, %s)" % (
            len(exemples), len(classes), source_intentions, "augmentée" if augmentees else "de base"))
        options_intentions = {
            "iterations": arguments.epochs,
            "taux": arguments.taux,
            "l2": arguments.l2,
            "graine": arguments.graine,
            "frequence_min": 1,
            "max_caracteristiques": arguments.max_caracteristiques,
            "lot": arguments.lot,
            "radicaux": True,
            "bigrammes": True,
            "sans_mots_vides": False,
            "proportion_validation": 0.15,
            "graine_validation": 2026,
        }
        depart = time.time()
        modele, rapport_intentions = entrainer_classifieur(torch, F, exemples, classes, options_intentions, device_torch)
        taille = ecrire_json(sortie / "intentions.json", modele)
        rapport_intentions["source"] = str(source_intentions).replace("\\", "/")
        rapport_intentions["augmentee"] = augmentees
        rapport_intentions["ecartes_evaluation"] = ecartes_eval
        rapport_intentions["duree_secondes"] = arrondir4(time.time() - depart)
        rapport_intentions["taille_octets"] = taille
        rapport["intentions"] = rapport_intentions
        journal("  validation interne : %d / %d (%.1f %%) | exactitude entraînement : %.1f %% | perte %.3f -> %.4f | %.1f s | %.0f Ko" % (
            rapport_intentions["validation_interne"]["correctes"], rapport_intentions["validation_interne"]["total"],
            100.0 * rapport_intentions["validation_interne"]["exactitude"],
            100.0 * rapport_intentions["entrainement_final"]["exactitude"],
            rapport_intentions["entrainement_final"]["perte_initiale"], rapport_intentions["entrainement_final"]["perte_finale"],
            rapport_intentions["duree_secondes"], taille / 1024.0))
        journal("  modèle écrit :", sortie / "intentions.json")
    else:
        if base and base.get("intentions"):
            intentions = base["intentions"]
        else:
            intentions = (charger_json(arguments.intentions, {}) or {}).get("intentions", {})
        exemples = []
        for intention, phrases in intentions.items():
            for phrase in phrases:
                exemples.append((phrase, intention))

    # --- Thésaurus ---
    if not arguments.sans_thesaurus:
        passages = (base or {}).get("passages", [])
        if not passages:
            raise SystemExit("Erreur : aucun passage dans %s (lancez outils/generer_grande_base.py)." % arguments.base)
        journal("Thésaurus : %d passages..." % len(passages))
        options_thesaurus = {
            "dimension": arguments.thesaurus_dim,
            "fenetre": arguments.thesaurus_fenetre,
            "negatifs": 5,
            "epochs": arguments.thesaurus_epochs,
            "taux": 0.01,
            "lot": 4096,
            "graine": arguments.graine,
            "frequence_min": 3,
            "vocabulaire_max": 15000,
            "mots_max": arguments.thesaurus_mots,
            "voisins": arguments.thesaurus_voisins,
            "similarite_min": arguments.similarite_min,
        }
        depart = time.time()
        thesaurus, rapport_thesaurus = entrainer_thesaurus(torch, F, passages, options_thesaurus, device_torch)
        taille = ecrire_json(sortie / "thesaurus.json", thesaurus)
        rapport_thesaurus["duree_secondes"] = arrondir4(time.time() - depart)
        rapport_thesaurus["taille_octets"] = taille
        rapport["thesaurus"] = rapport_thesaurus
        journal("  vocabulaire %d | %d mots avec voisins (%d liens) | perte %.3f -> %.4f | %.1f s | %.0f Ko" % (
            rapport_thesaurus["vocabulaire"], rapport_thesaurus["mots_avec_voisins"], rapport_thesaurus["liens"],
            rapport_thesaurus["perte_initiale"], rapport_thesaurus["perte_finale"],
            rapport_thesaurus["duree_secondes"], taille / 1024.0))
        journal("  thésaurus écrit :", sortie / "thesaurus.json")

    rapport["duree_totale_secondes"] = arrondir4(time.time() - debut)
    ecrire_json(sortie / "rapport_entrainement_colab.json", rapport, compact=False)
    journal("Durée totale : %.1f s" % rapport["duree_totale_secondes"])
    journal("Rapport écrit :", sortie / "rapport_entrainement_colab.json")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as erreur:
        print("Erreur :", erreur, file=sys.stderr)
        sys.exit(1)
