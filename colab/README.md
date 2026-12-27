# colab — entraîner Frya sur Google Colab (ou sur le PC)

Ce dossier contient tout ce qu'il faut pour entraîner les modèles de Frya avec
**PyTorch**, sur un GPU Google Colab gratuit ou sur un PC (CPU). Le notebook
installe lui-même **Frython 3.5.1** depuis les sources Rust officielles : c'est
lui qui exécute ensuite Frya, `evaluer.fy` et `tests_frya.fy`.

| Fichier | Rôle |
|---|---|
| `frython_ai_colab.ipynb` | Notebook prêt à ouvrir dans Google Colab : installe Rust + Frython, clone `frython-ai`, construit la grande base, entraîne les modèles, évalue, sauvegarde. |
| `entrainer_colab.py` | Script d'entraînement (le même que celui appelé par le notebook) : classifieur d'intentions + thésaurus. Fonctionne aussi sur le PC. |

## Utiliser le notebook sur Google Colab

1. Ouvrir [colab.research.google.com](https://colab.research.google.com), puis
   `Fichier` → `Importer un notebook` → choisir `colab/frython_ai_colab.ipynb`.
2. Choisir un environnement avec GPU (`Exécution` → `Modifier le type d'exécution`
   → `T4 GPU`), facultatif mais plus rapide.
3. `Exécution` → `Exécuter tout`. Le notebook :
   - installe Rust (`rustup`) puis compile Frython 3.5.1
     (`git clone --branch v3.5.1`, `cd natif && cargo build --release`) et copie
     le binaire dans `/usr/local/bin/frython` ;
   - clone `https://github.com/Artleboss2/frython-ai` dans `/content/frython-ai` ;
   - lance `python outils/collecter_sources.py` puis `python outils/generer_grande_base.py` ;
   - lance `python colab/entrainer_colab.py --device auto --sortie colab_resultats` ;
   - copie `intentions.json` et `thesaurus.json` dans `modele/` ;
   - lance `frython evaluer.fy`, `frython tests/tests_frya.fy` et une démonstration
     de `discuter.fy` ;
   - sauvegarde les résultats dans Google Drive (facultatif) et prépare
     `frython-ai-modele.zip` à télécharger.
4. Durée indicative : 8 à 15 min (dont 3 à 5 min de compilation de Frython).

## Utiliser le script sur le PC (sans Colab)

Depuis la racine du dépôt, avec Python 3 et PyTorch installés :

```bash
python outils/collecter_sources.py        # télécharge frython v3.5.1 + fryfri dans sources/
python outils/generer_grande_base.py      # construit donnees/grande_base.json + base_documentaire.json
python colab/entrainer_colab.py --device cpu --sortie colab_resultats
cp colab_resultats/intentions.json modele/intentions.json
cp colab_resultats/thesaurus.json modele/thesaurus.json
frython evaluer.fy
frython tests/tests_frya.fy
```

Options utiles de `entrainer_colab.py` :

| Option | Défaut | Effet |
|---|---|---|
| `--device` | `auto` | `auto`, `cpu` ou `cuda`. |
| `--sortie` | `colab_resultats` | Dossier des fichiers produits. |
| `--epochs` | 30 | Itérations du classifieur d'intentions. |
| `--max-caracteristiques` | 3000 | Taille maximale du vocabulaire. |
| `--thesaurus-epochs` | 10 | Itérations du thésaurus (word2vec skip-gram). |
| `--rapide` | — | Réglages courts pour un essai (12 et 3 itérations). |
| `--sans-intentions`, `--sans-thesaurus` | — | Ne pas réentraîner l'un des deux modèles. |

## Ce qui est produit

| Fichier | Contenu |
|---|---|
| `intentions.json` | Classifieur d'intentions (format `frython-ai/classifieur-texte` v1), lu par `classification_texte.charger`. |
| `thesaurus.json` | Voisins sémantiques (format `frython-ai/thesaurus` v1), option `thesaurus` de Frya. |
| `rapport_entrainement_colab.json` | Rapport lisible : données, options, validation interne, pertes, durées, tailles. |

Mesures de référence (26 décembre 2026, CPU, 2 556 exemples, 30 itérations) :
validation interne 373 / 384 (97,1 %), entraînement 100 %, perte 0,791 → 0,026,
modèle 262 Ko ; environ 6 s pour les intentions et 12 s pour le thésaurus (variable
selon la charge).

Aucun fait n'est appris : le modèle choisit l'intention, le thésaurus étend les
requêtes, et les réponses viennent toujours de la base vérifiée.
