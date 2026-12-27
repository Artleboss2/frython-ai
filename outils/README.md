# outils — collecte des sources, grande base et contrôle des données

Ces scripts Python servent **uniquement à fabriquer les données** de `donnees/`. Frya
elle-même n'utilise jamais Python : elle lit les fichiers JSON générés, écrits en Frython pur.

À lancer depuis la racine du dépôt.

| Script | Rôle | Commande |
|---|---|---|
| `collecter_sources.py` | Télécharge les archives officielles `Artleboss2/frython` (tag `v3.5.1`) et `Artleboss2/fryfri` (branche `main`) dans `sources/` avec `urllib` + `tarfile` (aucun git, aucun pip, aucun token). Options : `--dossier`, `--frython-tag`, `--frython-local CHEMIN`, `--fryfri-local CHEMIN`, `--sans-frython`, `--sans-fryfri`. | `python outils/collecter_sources.py` |
| `generer_grande_base.py` | Construit `donnees/grande_base.json` (passages de `documentation.md`, `README.md`, `llms*.txt`, exemples, paquets officiels, 80 paquets fryfri, sujets vérifiés ; questions synthétiques ; intentions augmentées) et `donnees/base_documentaire.json` (115 passages vérifiés lus par Frya). Refuse toute phrase de `evaluation.json`. Options : `--frython`, `--fryfri`, `--sortie-base`, `--sortie-documentaire`, `--sans-augmentation`. | `python outils/generer_grande_base.py` |
| `texte_fr.py` | Port Python exact de `traitement_texte` (normalisation, mots vides, racinisation, caractéristiques) ; importé par les générateurs et par `colab/entrainer_colab.py`. | — |
| `generer_connaissances.py` | Construit `donnees/connaissances.json` à partir du README vérifié de fryfri (liste des 80 paquets) et des sujets rédigés à la main. | `python outils/generer_connaissances.py CHEMIN_README_FRYFRI` |
| `generer_intentions.py` | Construit `donnees/intentions.json` (liste de base + `extra_intentions.json`). | `python outils/generer_intentions.py` |
| `generer_evaluation.py` | Construit `donnees/evaluation.json` (jeux tenus à l'écart, 43 questions hors domaine, 11 scénarios). Vérifie que chaque sujet attendu existe. | `python outils/generer_evaluation.py` |
| `verifier_donnees.py` | Contrôle la cohérence : pas de texte d'évaluation dans l'entraînement (y compris `grande_base.json`), identifiants uniques, 47 sujets, 80 paquets, 10 intentions, passages complets, formats de la base documentaire et du thésaurus. | `python outils/verifier_donnees.py` |

## Obtenir une grosse base de données

```bash
python outils/collecter_sources.py   # sources/frython (tag v3.5.1) + sources/fryfri (main)
python outils/generer_grande_base.py # donnees/grande_base.json + donnees/base_documentaire.json
python outils/verifier_donnees.py    # contrôles
```

Résultat mesuré le 26 décembre 2026 :

- `donnees/grande_base.json` (~1 Mo) : **574 passages** (118 documentation, 456 corpus),
  **580 Ko de texte**, **3 422 questions synthétiques**, **17 paires FAQ**, **2 557 exemples
  d'intentions** en 10 classes (2 556 utilisés après dédoublonnage) ;
- `donnees/base_documentaire.json` (~140 Ko) : **115 passages** vérifiés extraits de la
  documentation officielle (70 Ko de texte), avec titre, texte, mots-clés (tf × idf) et
  questions générées.

Les sources sont lues uniquement depuis les dépôts officiels ; `sources/` et
`colab_resultats/` sont ignorés par git. Pour réutiliser des dossiers déjà présents sur le
disque (hors ligne) : `python outils/collecter_sources.py --frython-local CHEMIN --fryfri-local CHEMIN`.

## Enchaîner avec l'entraînement

```bash
python colab/entrainer_colab.py --device auto --sortie colab_resultats
cp colab_resultats/intentions.json modele/intentions.json
cp colab_resultats/thesaurus.json modele/thesaurus.json
frython evaluer.fy
```

Voir `colab/README.md` (et le notebook `colab/frython_ai_colab.ipynb` pour Google Colab).
Après une modification des données de base :

```bash
python outils/verifier_donnees.py
frython entrainer.fy     # réentraînement local rapide (779 exemples)
frython evaluer.fy
```

Le README de fryfri utilisé comme source est celui du dépôt
[Artleboss2/fryfri](https://github.com/Artleboss2/fryfri) (tableau des 80 paquets).
`extra_intentions.json` contient les tournures ajoutées pour couvrir les erreurs observées
pendant les validations ; `verifier_donnees.py` garantit qu'aucune ne recopie une phrase de
`donnees/evaluation.json`.
