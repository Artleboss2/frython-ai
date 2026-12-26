# outils — génération et contrôle des données

Ces scripts Python servent **uniquement à fabriquer les données** de `donnees/`. Frya
elle-même n'utilise jamais Python : elle lit les fichiers JSON générés, écrits en Frython pur.

À lancer depuis la racine du dépôt.

| Script | Rôle | Commande |
|---|---|---|
| `generer_connaissances.py` | Construit `donnees/connaissances.json` à partir du README vérifié de fryfri (liste des 80 paquets) et des sujets rédigés à la main. | `python outils/generer_connaissances.py CHEMIN_README_FRYFRI` |
| `generer_intentions.py` | Construit `donnees/intentions.json` (liste de base + `extra_intentions.json`). | `python outils/generer_intentions.py` |
| `generer_evaluation.py` | Construit `donnees/evaluation.json` (jeux tenus à l'écart, 40 questions hors domaine, 11 scénarios). Vérifie que chaque sujet attendu existe. | `python outils/generer_evaluation.py` |
| `verifier_donnees.py` | Contrôle la cohérence : pas de texte d'évaluation dans l'entraînement, identifiants uniques, 47 sujets, 80 paquets, 10 intentions. | `python outils/verifier_donnees.py` |

Le README de fryfri utilisé comme source est celui du dépôt
[Artleboss2/fryfri](https://github.com/Artleboss2/fryfri) (tableau des 80 paquets).
`extra_intentions.json` contient les tournures ajoutées pour couvrir les erreurs observées
pendant les validations ; `verifier_donnees.py` garantit qu'aucune ne recopie une phrase de
`donnees/evaluation.json`.

Après une modification des données :

```bash
python outils/verifier_donnees.py
frython entrainer.fy
frython evaluer.fy
```
