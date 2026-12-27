# Décision : runtime local vérifié, entraînement sur Google Colab accepté

Date : 26 décembre 2026. Auteur : Arthur Godart. Projet : `frython-ai`.

## 1. La question posée

Faut-il :

- **Option A — petite IA locale** : un modèle compact, entraîné sur le Lenovo, qui tourne
  ensuite sur le Lenovo sans surcharger la machine ;
- **Option B — grosse IA sur Colab** : un plus gros modèle entraîné sur les GPU gratuits de
  Google Colab, avec des fichiers Colab soignés pour ne pas gaspiller les quotas ?

La première version de ce document retenait l'option A seule. Depuis, la demande a évolué :
Frya doit être **beaucoup plus puissante**, quitte à l'entraîner sur Google Colab, à condition
que les fichiers Colab installent Frython pour faire fonctionner l'IA, et que les scripts
puissent obtenir une grosse base de données.

## 2. Contraintes réelles mesurées

| Contrainte | Valeur |
|---|---|
| Machine | Lenovo, processeur **Intel Core i5-5300U** (2 cœurs, 4 fils, 2015) |
| Mémoire | **8 Go de RAM** |
| GPU | **aucun** (graphique intégré Intel HD) |
| Réseau | facultatif ; Frya fonctionne hors ligne |
| Objectif de fiabilité | « sans se tromper » : pas d'invention, réponse vérifiée ou abstention |
| Parcours utilisateur | conversation complète dans le terminal, en Frython |

## 3. Décision retenue : option C — les deux, séparément

**À l'exécution, Frya reste une petite IA locale à domaine fermé.** Rien ne change pour
l'utilisateur : elle tourne sur le Lenovo, hors ligne, tout en Frython pur, et ne répond qu'à
partir de sources vérifiées (47 sujets, 80 paquets, 115 passages de documentation officielle).

**Pour l'entraînement, Google Colab est accepté.** Le GPU ne sert qu'à entraîner plus vite des
modèles qui restent petits et lisibles par Frython :

1. **Plus de données vérifiées** : `outils/collecter_sources.py` télécharge les dépôts
   officiels `Artleboss2/frython` (tag `v3.5.1`) et `Artleboss2/fryfri` sans compte ni token ;
   `outils/generer_grande_base.py` en tire `donnees/grande_base.json` (574 passages,
   3 422 questions synthétiques, 2 557 exemples d'intentions augmentées, 17 paires FAQ) et
   `donnees/base_documentaire.json` (115 passages vérifiés lus par Frya).
2. **Classifieur d'intentions plus large** : 2 556 exemples au lieu de 779, 10 classes,
   3 000 caractéristiques, entraînement PyTorch (`colab/entrainer_colab.py`) : validation
   interne 373 / 384 (97,1 %), entraînement 100 %, perte 0,791 → 0,026, modèle 262 Ko.
3. **Thésaurus** : word2vec skip-gram sur les 574 passages (2 533 mots, 1 469 mots avec
   voisins), utilisé par Frya **en secours** avec une marge de score de 0,08.
4. **Base documentaire** : si aucun sujet vérifié ne répond, Frya cherche dans les 115 passages
   de la documentation officielle (seuil 0,32, même garde d'ancrage et de couverture).
5. **Garde d'ancrage ajustée** : couple `entrain` + mot du domaine (`model`, `frya`,
   `frython`, `colab`) ou `colab` + `entrain`/`model`/`frya`/`frython`, expressions « options
   en ligne de commande » et « aide en ligne de commande » (couverture complète exigée) : les 47
   questions vérifiées passent, les 43 questions hors domaine restent refusées (dont
   « entraînement sportif », « entraîner une IA aux échecs », « prix de Google Colab »).

Le notebook `colab/frython_ai_colab.ipynb` exécute toute la chaîne sur Colab : installation de
Rust, compilation de **Frython 3.5.1** (`cargo build --release` dans `natif/`, binaire copié
dans `/usr/local/bin/frython`), clone de `frython-ai`, collecte des sources, génération de la
grande base, entraînement, installation des modèles, puis `frython evaluer.fy`,
`frython tests/tests_frya.fy` et une démonstration de `discuter.fy`.

## 4. Pourquoi ce compromis

| Critère | Option C retenue |
|---|---|
| Utilisation sur le Lenovo | identique à l'option A : locale, hors ligne, rapide (~0,01 à 0,1 s par réponse) |
| Puissance des modèles | 3,3 fois plus d'exemples d'intentions, thésaurus, 115 passages de documentation en plus |
| « Sans se tromper » | préservé : aucun fait appris, réponses issues de sources vérifiées, abstention, garde renforcée |
| GPU | facultatif : le même script tourne en CPU (mesuré ~6 s pour les intentions et ~12 s pour le thésaurus) |
| Empreinte | ~262 Ko (modèle) + ~60 Ko (thésaurus) + ~140 Ko (base documentaire) + ~1 Mo (grande base) |
| Vérifiabilité | `frython evaluer.fy` : 120/120 intentions, 47/47 questions, 43/43 hors domaine, 44/44 scénarios ; 58/58 tests |
| Respect de « IA en Frython » | 100 % à l'exécution ; Python/PyTorch servent seulement à fabriquer les données et les modèles |

## 5. Ce qui reste hors du choix (option B pure)

Un vrai modèle génératif (répondre à tout, rédiger, traduire) n'est toujours pas retenu : il
faudrait un jeu de données large et non vérifiable, un moteur d'inférence sur le Lenovo sans
GPU, et accepter des réponses inventées, contraires à l'objectif « sans se tromper ». Le
compromis retenu renforce Frya dans son domaine sans perdre cette garantie.

## 6. Conséquences et limites assumées

- Frya est **experte de son domaine**, pas généraliste.
- Une question hors sujet est refusée proprement (43/43 au test, dont 23 questions pièges
  proches du vocabulaire : « version de Windows », « installer Firefox », « paquets npm »,
  « entraînement sportif », « prix de Google Colab »...).
- La garde d'ancrage (produit, paquet, exemple, entraînement/Colab accompagné d'un mot du
  domaine, options en ligne de commande, ou 2e personne) et la garde de couverture (seuil 0,55)
  limitent les réponses hors sujet ; un mot du domaine seul ou une question sans aucun de ces
  ancrages reste refusé par prudence.
- Le thésaurus, appris sur 580 Ko, a des voisins parfois bruités : il ne sert qu'en secours,
  avec une marge de score, et peut être désactivé (`"thesaurus": ""`).
- La base documentaire est un secours : elle peut renvoyer un passage voisin plutôt que le
  passage idéal.
- Les chiffres d'évaluation sont reproductibles : `donnees/evaluation.json` est tenu à l'écart
  de l'entraînement, `outils/verifier_donnees.py` et `colab/entrainer_colab.py` le contrôlent,
  et `resultats/evaluation.json` contient le détail complet.
