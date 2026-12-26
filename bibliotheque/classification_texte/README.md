# classification_texte

Classification de texte écrite en **Frython pur**, inspirée de scikit-learn : régression
logistique multinomiale entraînée par descente de gradient stochastique (SGD) sur des
caractéristiques binaires creuses produites par `traitement_texte`. Aucun module externe,
aucun accès fichier ni réseau.

## API

| Élément | Rôle |
|---|---|
| `entrainer(textes, etiquettes, options)` | Entraîne et retourne un `ClassifieurTexte`. |
| `charger(donnees)` | Reconstruit un classifieur depuis un dictionnaire JSON (`vers_dict`). |
| `diviser_donnees(textes, etiquettes, proportion_test=0.2, graine=42)` | Découpe déterministe entraînement / test. |
| `ClassifieurTexte` | `entrainer`, `probabilites(texte)`, `predire(texte)`, `evaluation(textes, etiquettes)`, `vers_dict()`. |

- `predire(texte)` retourne `{"classe", "confiance", "candidates"}` (3 meilleurs candidats).
- `evaluation` retourne `{"total", "correctes", "exactitude", "matrice", "erreurs"}`.
- Format sérialisé : `format = "frython-ai/classifieur-texte"`, `version = 1`, poids arrondis
  à 4 décimales.

## Options d'entraînement

| Option | Défaut | Rôle |
|---|---|---|
| `iterations` | 80 | Passes SGD sur les exemples (mélange Fisher-Yates déterministe). |
| `taux` | 0.5 | Pas d'apprentissage. |
| `l2` | 0.0001 | Régularisation L2. |
| `graine` | 42 | Graine du mélange (résultats reproductibles). |
| `frequence_min` | 1 | Fréquence minimale d'un terme pour entrer dans le vocabulaire. |
| `radicaux` | `Vrai` | Racinisation légère des mots. |
| `bigrammes` | `Vrai` | Ajout des bigrammes de mots. |
| `sans_mots_vides` | `Faux` | Retrait des mots vides (les conserver aide aux phrases courtes). |

## Exemple

```frython
importer classification_texte
modele = classification_texte.entrainer(
    ["bonjour", "salut", "merci", "au revoir"],
    ["salutation", "salutation", "remerciement", "au_revoir"],
    {"iterations": 60}
)
afficher(modele.predire("salut"))
donnees = modele.vers_dict()
copie = classification_texte.charger(donnees)
```

Démonstration : `frython bibliotheque/classification_texte/demonstration.fy`.
