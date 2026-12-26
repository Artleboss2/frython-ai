# Architecture de Frya

Frya est un moteur de dialogue à domaine fermé, écrit en Frython pur. Elle combine un
classifieur d'intentions entraîné localement, une recherche documentaire TF-IDF sur une base
vérifiée et des règles de dialogue. Aucune donnée n'est envoyée sur Internet.

## 1. Vue d'ensemble

```
message utilisateur
        │
        ▼
traitement_texte.normaliser / mots / mots_cles
        │
        ├──────────────► classification_texte (régression logistique multinomiale)
        │                    → intention + confiance (10 classes)
        │
        ├──────────────► entités paquets (80 paquets, alias, ambigus)
        │
        ├──────────────► recherche_texte.IndexTFIDF (47 sujets vérifiés)
        │                    → score cosinus + garde de couverture et d'ancrage
        │
        ▼
règles de dialogue (paquet frya)
  politesse · attente d'un paquet · fiche/exemple/action · contexte · relance
        │
        ▼
réponse = base vérifiée ou variante de reponses.json, sinon abstention
```

## 2. Les paquets (`bibliotheque/`)

| Paquet | Rôle | Points clés |
|---|---|---|
| `donnees_json` | JSON en Frython | parser optimisé (index par caractères, `"".joindre`), `analyser`, `formater`, `vers_texte`, `valider` |
| `traitement_texte` | texte français | `sans_accents`, `normaliser`, `mots`, `mots_vides`, `sans_mots_vides`, `racine`, `mots_cles`, `ngrammes`, `caracteristiques` |
| `recherche_texte` | recherche | `IndexTFIDF` (TF sous-linéaire `1 + ln(tf)`, IDF lissé, cosinus), `BM25`, `similarite_cosinus` |
| `classification_texte` | apprentissage | `ClassifieurTexte`, `entrainer`, `charger`, `diviser_donnees`, `evaluation` ; SGD softmax, L2, graine fixe |
| `frya` | dialogue | `Assistant(connaissances, modele, reponses, options)`, `repondre`, `reinitialiser` |

Chaque paquet est importable depuis la racine du dépôt par son nom de dossier
(`importer frya`, `importer recherche_texte`), comme les paquets de fryfri.

## 3. Données et outils de génération

| Fichier | Contenu | Origine |
|---|---|---|
| `donnees/connaissances.json` | 47 sujets (`id`, `theme`, `questions`, `mots_cles`, `reponse`), 80 paquets fryfri (description, statut, alias, exemple), `ambigus`, `ambigus_forts`, `date_maj` | `outils/generer_connaissances.py` (source : README vérifié de fryfri + sujets rédigés) |
| `donnees/reponses.json` | variantes de politesse et de refus (`salutation`, `etat`, `remerciement`, `au_revoir`, `mecontentement`, `confirmation`, `annulation`, `hors_sujet`, `abstention`, `abstention_suivi`) | rédigé à la main |
| `donnees/intentions.json` | 779 phrases étiquetées en 10 intentions | `outils/generer_intentions.py` + `outils/extra_intentions.json` |
| `donnees/evaluation.json` | 120 intentions, 47 questions, 40 questions hors domaine (dont 20 proches du vocabulaire), 11 scénarios (44 tours) | `outils/generer_evaluation.py` |

`outils/verifier_donnees.py` contrôle qu'aucun texte d'évaluation d'intention n'est présent
dans l'entraînement, que les identifiants de sujets sont uniques, que chaque sujet attendu
existe et que les compteurs (47 sujets, 80 paquets, 10 intentions) sont bons.

Sujets avec `{entite}` : la réponse contient un emplacement rempli avec le nom du paquet
(`frython --install {entite}`) ; si l'entité manque, `reponse_sans_entite` est utilisée et
Frya demande le paquet (`demande_entite`).

## 4. Classifieur d'intentions

- **Modèle** : régression logistique multinomiale (softmax) sur caractéristiques binaires
  creuses : mots (radicaux) + bigrammes de `traitement_texte.caracteristiques`.
- **Entraînement** : descente de gradient stochastique, 80 itérations, taux 0,5, L2 1e-4,
  graine 42, mélange Fisher-Yates déterministe. 779 exemples, 10 classes, ~3 000
  caractéristiques.
- **Sortie** : `{"classe", "confiance", "candidates"}` (probabilités softmax, 3 meilleurs).
- **Format** : `modele/intentions.json` (format `frython-ai/classifieur-texte`, version 1),
  JSON compact, poids arrondis à 4 décimales (~266 Ko). `modele/rapport_entrainement.json`
  garde les options, la validation interne et la perte.
- **10 intentions** : `question`, `salutation`, `etat`, `remerciement`, `au_revoir`, `suivi`,
  `mecontentement`, `confirmation`, `annulation`, `hors_sujet`.

## 5. Déroulement d'une réponse (`frya.Assistant.repondre`)

1. **Normalisation** : minuscules, accents retirés, politesses et formules de fin retirées ;
   un message de moins de 3 caractères (sauf « ok ») s'abstient sans rien déclencher.
   Détection de l'intention et de la confiance.
2. **Attente d'un paquet** : si Frya vient de demander « Quel paquet ? », le message suivant
   est interprété comme un nom de paquet ; `annuler` ou `confirmation` gèrent l'attente.
3. **Intentions de conversation** : salutation, état, remerciement, mécontentement, au revoir
   (score ≥ `seuil_intention` 0,60) ; `confirmation`/`annulation` seulement si le message est
   court (≤ 3 mots). `au_revoir` termine la conversation et efface le contexte.
4. **Entité directe** : nom de paquet présent dans le message → fiche, exemple ou action
   (`ACTIONS_SUJETS` : `retirer` → `frython_paquet_retirer`, `installer` →
   `frython_paquet_installer`, `creer` → `frython_paquet_creer`, `maj` →
   `frython_paquet_maj`).
5. **Contexte** : Frya mémorise `sujet_courant` et `entite_courante` (et l'historique des
   messages en RAM). Une relance (intention `suivi` ou tournure avec « et », « le », « son »,
   « ce »...) réutilise l'entité du paquet en cours (« Et un exemple ? » → exemple du paquet,
   « Comment le désinstaller ? » → `frython --retirer-paquet NOM`). Un refus hors domaine
   efface le contexte ; une abstention simple le conserve.
6. **Recherche FAQ** : index TF-IDF sur `questions + mots_cles + theme + id` des 47 sujets.
   - **Seuil** : score cosinus ≥ `seuil_faq` 0,30.
   - **Garde de couverture** (`_requete_recevable`) : au moins 55 % des termes utiles de la
     requête existent dans l'index, au moins un terme non interrogatif (sauf requête d'un seul
     terme), et les verbes de demande (« peux », « donne », « explique »...) ne comptent pas
     comme termes de sujet.
   - **Garde d'ancrage** (hors relance contextuelle) : la requête doit nommer un produit
     (`frython`, `frya`, `fryfri`, `fy`), un paquet, un exemple (`exemple`), ou s'adresser à
     Frya (marqueurs de 2e personne : `tu`, `t`, `te`, `ton`, `ta`, `tes`, `toi`, `vous`...).
     Si le seul ancrage est le mot `paquet`, la couverture doit être complète (1,0). En
     relance contextuelle (contexte actif et intention `suivi` ou tournure de relance), le
     contexte tient lieu d'ancrage. Cette règle bloque les questions hors domaine qui
     partagent le vocabulaire du domaine (« version de Windows », « installer Firefox »,
     « paquets npm »...).
   - **Ambiguïtés levées** : « Qui t'a créée ? » (2e personne) vise `frya_creation` ;
     une question qui nomme explicitement Frython vise `frython_version` pour la version.
   - **Exemple contextuel** : si le sujet retrouvé est `frya_exemple_general` et qu'un paquet
     est en cours, Frya donne l'exemple de ce paquet.
   - **Refus via la FAQ** : si le sujet retrouvé est `frya_hors_domaine`, la réponse est un
     refus avec `abstention = Vrai` et le contexte est effacé.
7. **Hors-sujet / abstention** : intention `hors_sujet` avec confiance ≥ 0,55, `suivi` sans
   réponse → `abstention_suivi`, sinon réponse d'abstention générique. `abstention` vaut `Vrai`.

Résultat retourné : `{reponse, intention, confiance, source, entite, abstention, termine}`.
`source` vaut `intention:<nom>`, `frython_paquet_*`/`frya_*` (sujet vérifié), `paquet:<nom>`
(fiche ou exemple d'un paquet), `attente` ou `abstention`.

### Options de l'assistant

| Option | Défaut | Effet |
|---|---|---|
| `seuil_intention` | 0,60 | confiance minimale pour les intentions de conversation |
| `seuil_hors_sujet` | 0,55 | confiance minimale pour un refus « hors sujet » explicite |
| `seuil_faq` | 0,30 | score TF-IDF minimal pour répondre avec un sujet |
| `couverture_min` | 0,55 | part minimale des termes de la requête présents dans l'index |
| `variantes` | `Vrai` | alterne les formulations de politesse |

## 6. Entités paquets

- 80 paquets chargés depuis `connaissances.json` avec leurs alias normalisés.
- Les noms ambigus (`ambigus`) demandent une précision ; `ambigus_forts` (`exemple`) exige le
  nom complet.
- Actions détectées par expressions (`_action_paquet`) : désinstaller/retirer, installer,
  créer, mettre à jour, exemple/utiliser. Chaque action route vers le sujet
  `frython_paquet_*` correspondant (table `ACTIONS_SUJETS`) avec l'entité en contexte.

## 7. Entraînement et évaluation

- `entrainer.fy` : validation interne sur 15 % (graine 2026), puis modèle final sur 100 % des
  exemples. Écrit le modèle compact et le rapport.
- `evaluer.fy` : recharge le modèle, mesure (1) l'exactitude des intentions sur 120 phrases
  tenues à l'écart, (2) la source retrouvée sur 47 questions, (3) l'abstention sur 40 questions
  hors domaine, (4) 44 tours de scénarios multi-tours (intentions, sources, entités,
  abstentions, extraits obligatoires/interdits). Code de sortie 1 si un objectif n'est pas
  atteint (intentions ≥ 90 %, questions ≥ 90 %, hors domaine = 100 %, scénarios = 100 %).
- `tests/tests_frya.fy` : vérifications unitaires des cinq paquets, de conversations types,
  de la garde d'ancrage, des messages minuscules et de la conservation du contexte.

### Résultats du 26 décembre 2026

| Mesure | Valeur |
|---|---|
| Validation interne | 97 / 116 (83,6 %) |
| Intentions (tenues à l'écart) | 120 / 120 (100 %) |
| Questions vérifiées | 44 / 47 (93,6 %) — 3 formulations sans ancrage refusées par prudence |
| Hors domaine (dont 20 questions pièges) | 40 / 40 (100 %) |
| Scénarios multi-tours | 44 / 44 tours |
| Entraînement | 779 exemples, 10 intentions, perte 0,814 → 0,0019, ~55 s |

## 8. Performances et limites

- Démarrage mesuré sur le Lenovo : ~7 à 9 s selon la charge (base 0,5–1,3 s, modèle 5,5–6,7 s
  pour l'analyseur JSON en Frython pur, index et entités ~1 s). Réponse : 0,01–0,1 s.
  Mémoire : quelques mégaoctets.
- Le classifieur statistique peut se tromper sur des phrases très courtes ambiguës ; les
  seuils de confiance et l'abstention évitent la plupart des mauvaises réponses.
- La recherche est lexicale (racines françaises simples) : pas de synonymes appris, pas de
  correction de fautes lourdes.
- Une question du domaine sans terme d'ancrage est refusée ; une question hors domaine qui
  partage beaucoup de termes avec la base et contient un ancrage ou une relance contextuelle
  peut recevoir la réponse du sujet proche.
- Aucun contenu n'est appris à l'exécution : pour ajouter un savoir, il faut éditer les
  données (`outils/`) puis relancer `frython entrainer.fy`.
