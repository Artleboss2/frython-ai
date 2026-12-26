# traitement_texte

Préparation de texte français écrite en **Frython pur**, inspirée de NLTK (tokenisation, mots
vides, racinisation légère) et de spaCy (normalisation, pipeline de caractéristiques).
Aucun module externe, aucun accès fichier ou réseau.

## Fonctions

| Fonction | Rôle |
|---|---|
| `sans_accents(texte)` | Retire accents et ligatures (casse des lettres non accentuées conservée). |
| `normaliser(texte)` | Minuscules, sans accents, ponctuation et tirets remplacés par des espaces, espaces réduits. |
| `mots(texte)` | Liste des mots d'un texte déjà normalisé. |
| `mots_vides()` | Liste des mots vides français. |
| `sans_mots_vides(liste_mots)` | Retire les mots vides d'une liste de mots. |
| `racine(mot)` | Racine légère pour rapprocher les variantes (`installer`, `installation` → `install`). |
| `mots_cles(texte)` | Pipeline complet : normalisation → mots → sans mots vides → racines. |
| `ngrammes(liste_mots, n=2)` | Groupes de `n` mots consécutifs. |
| `caracteristiques(texte, options)` | Dictionnaire de caractéristiques binaires pour le classifieur (mots + bigrammes). |

Options de `caracteristiques` : `radicaux` (défaut `Vrai`), `bigrammes` (défaut `Vrai`),
`sans_mots_vides` (défaut `Faux`).

## Racinisation

Suffixes du plus long au plus court (`issements`, `ations`, `ement`, `tion`, `iques`... puis
`es`, `er`, `s`, `x`, `e`). La liste ne contient volontairement ni `ment` seul ni les
terminaisons verbales `ons/ont/ais/ait/aient` : `comment` reste `comment`, `document` reste
`document`, et `fonctionnement` rejoint `fonctionne` (`fonctionn`).

## Exemple

```frython
importer traitement_texte
afficher(traitement_texte.mots_cles("Comment installer les paquets ?"))
afficher(traitement_texte.racine("documentation"))
```

Démonstration : `frython bibliotheque/traitement_texte/demonstration.fy`.
