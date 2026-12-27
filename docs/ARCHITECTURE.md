# Architecture de Frya

Frya est un moteur de dialogue à domaine fermé, écrit en Frython pur. Elle combine un
classifieur d'intentions entraîné, une recherche documentaire TF-IDF sur une base vérifiée
(sujets + documentation officielle), un thésaurus facultatif et des règles de dialogue. Aucune
donnée n'est envoyée sur Internet.

## 1. Vue d'ensemble

```
message utilisateur
        │
        ▼
traitement_texte.normaliser / mots / mots_cles
        │
        ├──────────────► classification_texte (régression logistique multinomiale, PyTorch ou SGD)
        │                    → intention + confiance (10 classes)
        │
        ├──────────────► entités paquets (80 paquets, alias, ambigus)
        │
        ├──────────────► recherche_texte.IndexTFIDF (47 sujets vérifiés)
        │                    → score cosinus + garde de couverture et d'ancrage
        │                    → secours : recherche pondérée par le thésaurus (marge de score)
        │
        ├──────────────► recherche_texte.IndexTFIDF (115 passages de documentation)
        │                    → secours si aucun sujet vérifié ne répond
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
| `recherche_texte` | recherche | `IndexTFIDF` (TF sous-linéaire `1 + ln(tf)`, IDF lissé, cosinus) avec `rechercher` et `rechercher_pondere`, `BM25`, `similarite_cosinus` |
| `classification_texte` | apprentissage | `ClassifieurTexte`, `entrainer`, `charger`, `diviser_donnees`, `evaluation` ; SGD softmax, L2, graine fixe |
| `frya` | dialogue | `Assistant(connaissances, modele, reponses, options)`, `repondre`, `reinitialiser` ; `VERSION = "1.1.0"` |

Chaque paquet est importable depuis la racine du dépôt par son nom de dossier
(`importer frya`, `importer recherche_texte`), comme les paquets de fryfri.

## 3. Données et outils de génération

| Fichier | Contenu | Origine |
|---|---|---|
| `donnees/connaissances.json` | 47 sujets (`id`, `theme`, `questions`, `mots_cles`, `reponse`), 80 paquets fryfri (description, statut, alias, exemple), `ambigus`, `ambigus_forts`, `date_maj` | `outils/generer_connaissances.py` (source : README vérifié de fryfri + sujets rédigés) |
| `donnees/reponses.json` | variantes de politesse et de refus (`salutation`, `etat`, `remerciement`, `au_revoir`, `mecontentement`, `confirmation`, `annulation`, `hors_sujet`, `abstention`, `abstention_suivi`) | rédigé à la main |
| `donnees/intentions.json` | 779 phrases étiquetées en 10 intentions | `outils/generer_intentions.py` + `outils/extra_intentions.json` |
| `donnees/evaluation.json` | 120 intentions, 47 questions, 43 questions hors domaine (dont 23 proches du vocabulaire), 11 scénarios (44 tours) | `outils/generer_evaluation.py` |
| `donnees/grande_base.json` | 574 passages (118 documentation + 456 corpus : llms, exemples, paquets officiels, 80 paquets fryfri, sujets vérifiés), 580 Ko de texte, 3 422 questions synthétiques, 17 paires FAQ, 2 557 exemples d'intentions augmentées (2 556 utilisés après dédoublonnage) | `outils/collecter_sources.py` + `outils/generer_grande_base.py` |
| `donnees/base_documentaire.json` | 115 passages vérifiés de `documentation.md` et `README.md` (titre, texte, mots-clés tf × idf, questions) | `outils/generer_grande_base.py` |
| `modele/intentions.json` | modèle d'intentions au format `frython-ai/classifieur-texte` v1 | `colab/entrainer_colab.py` (livré) ou `entrainer.fy` (local de base) |
| `modele/thesaurus.json` | voisins sémantiques au format `frython-ai/thesaurus` v1 | `colab/entrainer_colab.py` |

`outils/verifier_donnees.py` contrôle qu'aucun texte d'évaluation d'intention n'est présent
dans l'entraînement (y compris dans `grande_base.json`), que les identifiants de sujets et de
passages sont uniques, que chaque sujet attendu existe, que les compteurs (47 sujets, 80
paquets, 10 intentions) sont bons et que la base documentaire et le thésaurus ont le bon format.

Sujets avec `{entite}` : la réponse contient un emplacement rempli avec le nom du paquet
(`frython --install {entite}`) ; si l'entité manque, `reponse_sans_entite` est utilisée et
Frya demande le paquet (`demande_entite`).

## 4. Classifieur d'intentions

- **Modèle** : régression logistique multinomiale (softmax) sur caractéristiques binaires
  creuses : mots (radicaux) + bigrammes de `traitement_texte.caracteristiques`.
- **Format** : `modele/intentions.json` (`frython-ai/classifieur-texte`, version 1), JSON
  compact, poids arrondis à 4 décimales.
- **Sortie** : `{"classe", "confiance", "candidates"}` (probabilités softmax, 3 meilleurs).
- **10 intentions** : `question`, `salutation`, `etat`, `remerciement`, `au_revoir`, `suivi`,
  `mecontentement`, `confirmation`, `annulation`, `hors_sujet`.
- **Entraînement livré (Colab / PyTorch)** : `colab/entrainer_colab.py` lit les 2 556 exemples
  de `donnees/grande_base.json` (2 557 moins un doublon), 10 classes, 3 000 caractéristiques
  au maximum, Adam, 30 itérations, taux 0,05, L2 1e-4, lots de 256, graine 42, validation
  interne 15 % (graine 2026). Mesures CPU : validation 373 / 384 (97,1 %), entraînement
  100 %, perte 0,791 → 0,026, modèle 262 Ko, ~6 s pour les intentions. Le GPU Colab exécute
  le même code.
- **Entraînement local de base** : `entrainer.fy` lit `donnees/intentions.json` (779 exemples),
  SGD 80 itérations, taux 0,5, L2 1e-4, graine 42, ~55 s sur le Lenovo. Il écrase
  `modele/intentions.json` par le modèle de base et écrit `modele/rapport_entrainement.json`.
- **Thésaurus** : word2vec skip-gram (negative sampling) entraîné sur les 574 passages
  (vocabulaire 2 533, dimension 64, fenêtre 4, 10 itérations, 5 négatifs) ; 1 469 mots avec
  3 voisins, 4 299 liens, similarité minimale 0,55 ; ~12 s sur CPU, 60 Ko.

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
   « Comment le désinstaller ? » → `frython --retirer-paquet NOM`). **Un refus n'efface ni le
   paquet ni le sujet en cours** : après « Comment installer Word sur mon PC ? », « Comment le
   désinstaller ? » reprend le paquet précédent. Seul `au_revoir` efface le contexte. Après un
   refus (`refus_recent`), une relance contextuelle n'est acceptée que pour une action sur le
   paquet en cours (`frython_paquet_*`) ou un exemple : « Et sa version ? » après une question
   météo repasse la garde et s'abstient.
6. **Recherche FAQ** : index TF-IDF sur `questions + mots_cles + theme + id` des 47 sujets.
   - **Seuil** : score cosinus ≥ `seuil_faq` 0,30.
   - **Garde de couverture** (`_requete_recevable`) : au moins 55 % des termes utiles de la
     requête existent dans l'index, au moins un terme non interrogatif (sauf requête d'un seul
     terme), et les verbes de demande (« peux », « donne », « explique »...) ne comptent pas
     comme termes de sujet.
   - **Garde d'ancrage** (hors relance contextuelle) : la requête doit nommer ou contenir :
     - un produit : `frython`, `frya`, `fryfri`, `fy` ;
     - un exemple : `exemple` ;
     - un couple du domaine : radical `entrain` + l'un de `model`, `frya`, `frython`, `colab` ;
       ou `colab` + l'un de `entrain`, `model`, `frya`, `frython` ;
     - une expression d'aide : « option(s) en ligne de commande », « option(s) de la ligne de
       commande », « aide en ligne de commande » ;
     - un destinataire : marqueurs de 2e personne (`tu`, `t`, `te`, `ton`, `ta`, `tes`, `toi`,
       `vous`...).
     Deux ancrages exigent une couverture complète (1,0) : le mot `paquet` seul, et les
     expressions « option(s) en ligne de commande » / « aide en ligne de commande ». En relance
     contextuelle (contexte actif et intention `suivi` ou tournure de relance), le contexte
     tient lieu d'ancrage — sauf après un refus, où il ne sert qu'au paquet en cours (voir
     étape 5). Cette règle laisse passer les trois questions du domaine sur l'entraînement,
     Colab et les options en ligne de commande, tout en bloquant « entraîner mon chien »,
     « entraînement sportif », « entraîner une IA aux échecs », « prix de Google Colab »,
     « ligne de commande Windows », « version de Windows », « installer Firefox », « paquets
     npm »...
   - **Recherche étendue (thésaurus, secours)** : si la recherche directe n'est pas acceptée
     (score < 0,30 ou garde fausse), Frya calcule des poids de requête `{terme: 1,0}` +
     voisins `{voisin: poids_expansion 0,5}` (jamais pour les produits, `paquet`, `exemple`,
     interrogatifs et mots faibles ; jamais pour le mot lui-même) et appelle
     `index.rechercher_pondere`. Le résultat n'est accepté que si son score ≥ `seuil_faq` +
     `marge_expansion` (0,38) et si la garde passe. Sans thésaurus, cette étape ne fait rien.
   - **Ambiguïtés levées** : « Qui t'a créée ? » (2e personne) vise `frya_creation` ;
     une question qui nomme explicitement Frython vise `frython_version` pour la version.
   - **Exemple contextuel** : si le sujet retrouvé est `frya_exemple_general` et qu'un paquet
     est en cours, Frya donne l'exemple de ce paquet.
   - **Refus via la FAQ** : si le sujet retrouvé est `frya_hors_domaine`, la réponse est un
     refus avec `abstention = Vrai` (le contexte est conservé).
7. **Base documentaire (secours, hors relance contextuelle)** : si aucun sujet vérifié n'a
   répondu, Frya charge `donnees/base_documentaire.json` au premier besoin, construit un index
   TF-IDF sur `titre + questions + mots_cles` des 115 passages, applique la même garde
   (`couverture_doc_min` 0,55, ancrage identique), puis :
   - recherche directe ; si score < `seuil_doc` 0,32, recherche étendue par le thésaurus
     acceptée seulement si score ≥ `seuil_doc` + `marge_expansion` (0,40) ;
   - réponse : « D'après la documentation Frython (source — « titre ») : » + texte du passage,
     avec `source = "doc:<id>"` ; `abstention = Faux`.
   Si le fichier est absent ou invalide, Frya continue normalement (aucune erreur).
8. **Hors-sujet / abstention** : intention `hors_sujet` avec confiance ≥ 0,55 (`abstention =
   Vrai`, contexte conservé), `suivi` sans réponse → `abstention_suivi`, sinon réponse
   d'abstention générique.

Résultat retourné : `{reponse, intention, confiance, source, entite, abstention, termine}`.
`source` vaut `intention:<nom>`, `frython_paquet_*`/`frya_*` (sujet vérifié), `doc:<id>`
(passage de documentation), `paquet:<nom>` (fiche ou exemple d'un paquet), `attente` ou
`abstention`.

### Options de l'assistant

| Option | Défaut | Effet |
|---|---|---|
| `seuil_intention` | 0,60 | confiance minimale pour les intentions de conversation |
| `seuil_hors_sujet` | 0,55 | confiance minimale pour un refus « hors sujet » explicite |
| `seuil_faq` | 0,30 | score TF-IDF minimal pour répondre avec un sujet |
| `couverture_min` | 0,55 | part minimale des termes de la requête présents dans l'index |
| `variantes` | `Vrai` | alterne les formulations de politesse |
| `thesaurus` | `"modele/thesaurus.json"` | chemin du thésaurus ; `""` le désactive |
| `poids_expansion` | 0,5 | poids des voisins ajoutés par le thésaurus |
| `marge_expansion` | 0,08 | marge de score exigée d'une réponse trouvée par le thésaurus |
| `base_documentaire` | `"donnees/base_documentaire.json"` | chemin de la base documentaire ; `""` la désactive |
| `seuil_doc` | 0,32 | score TF-IDF minimal pour répondre avec un passage de documentation |
| `couverture_doc_min` | 0,55 | part minimale des termes présents dans l'index documentaire |

## 6. Entités paquets

- 80 paquets chargés depuis `connaissances.json` avec leurs alias normalisés.
- Les noms ambigus (`ambigus`) demandent une précision ; `ambigus_forts` (`exemple`) exige le
  nom complet.
- Actions détectées par expressions (`_action_paquet`) : désinstaller/retirer, installer,
  créer, mettre à jour, exemple/utiliser. Chaque action route vers le sujet
  `frython_paquet_*` correspondant (table `ACTIONS_SUJETS`) avec l'entité en contexte.

## 7. Entraînement et évaluation

- `outils/collecter_sources.py` télécharge les archives officielles (`frython` tag `v3.5.1`,
  `fryfri` branche `main`) avec `urllib` + `tarfile` ; `--frython-local` / `--fryfri-local`
  copient un dossier local.
- `outils/generer_grande_base.py` découpe `documentation.md`, `README.md`, `llms*.txt`,
  exemples, paquets officiels et 80 paquets fryfri en passages, calcule les mots-clés
  (tf × idf pour la documentation), génère les questions synthétiques et augmente les
  10 intentions (2 557 exemples). Il refuse toute phrase de `evaluation.json`.
- `colab/entrainer_colab.py` entraîne le classifieur (PyTorch) et le thésaurus ; il écarte
  aussi toute phrase d'évaluation.
- `entrainer.fy` : validation interne sur 15 % (graine 2026), puis modèle final sur 100 % des
  exemples de `donnees/intentions.json`. Écrit le modèle compact et le rapport.
- `evaluer.fy` : recharge le modèle, mesure (1) l'exactitude des intentions sur 120 phrases
  tenues à l'écart, (2) la source retrouvée sur 47 questions, (3) l'abstention sur 43 questions
  hors domaine, (4) 44 tours de scénarios multi-tours (intentions, sources, entités,
  abstentions, extraits obligatoires/interdits). Code de sortie 1 si un objectif n'est pas
  atteint (intentions ≥ 90 %, questions ≥ 90 %, hors domaine = 100 %, scénarios = 100 %).
- `tests/tests_frya.fy` : 58 vérifications unitaires des cinq paquets (dont
  `rechercher_pondere`), de conversations types, de la garde d'ancrage (dont entraînement,
  Colab, options en ligne de commande et cinq pièges hors domaine), de la documentation en
  secours (active et désactivée), des messages minuscules et du contexte après un refus.

### Résultats du 26 décembre 2026

| Mesure | Valeur |
|---|---|
| Validation interne (Colab, 384 phrases) | 373 / 384 (97,1 %) |
| Intentions (tenues à l'écart) | 120 / 120 (100 %) |
| Questions vérifiées | 47 / 47 (100 %) |
| Hors domaine (dont 23 questions pièges) | 43 / 43 (100 %) |
| Scénarios multi-tours | 44 / 44 tours |
| Tests automatiques | 58 / 58 |
