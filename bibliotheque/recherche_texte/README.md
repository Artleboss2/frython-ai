# recherche_texte

Recherche documentaire écrite en **Frython pur** : index TF-IDF avec similarité cosinus
(inspiré de scikit-learn) et classement Okapi BM25 (inspiré de rank_bm25). Aucun module
externe, aucun accès fichier ou réseau.

## Contenu

| Élément | Rôle |
|---|---|
| `IndexTFIDF(documents, options)` | Indexe une liste de textes et retrouve les plus proches d'une requête. |
| `BM25(documents, k1=1.5, b=0.75)` | Classement Okapi BM25. |
| `similarite_cosinus(vecteur_a, vecteur_b)` | Similarité entre deux vecteurs `{terme: poids}`. |

### IndexTFIDF

- Options : `sous_lineaire` (défaut `Vrai`, TF = `1 + ln(tf)`), `lissage` (défaut `1.0`,
  IDF = `ln((1 + N) / (lissage + df)) + 1`), `normaliser` (défaut `Vrai`).
- Méthodes : `entrainer(documents)`, `vecteur(texte)`, `similarite(texte_a, texte_b)`,
  `rechercher(requete, nombre=5)`, `rechercher_pondere(ponderations, nombre=5)`, `taille()`,
  `vocabulaire()`, `document(indice)`.
- `rechercher` retourne une liste triée de `{"indice", "score", "document"}`, score entre 0 et 1.
- `rechercher_pondere` prend des poids de requête explicites `{terme: poids}` (par exemple
  `{"installer": 1.0, "ajouter": 0.5}` pour étendre une requête avec un thésaurus) : chaque
  terme est multiplié par son IDF, le vecteur est normalisé, puis comparé par cosinus à
  l'index. Les termes inconnus de l'index sont ignorés ; un vecteur vide retourne `[]`.
- Tokenisation par `traitement_texte.mots_cles` (minuscules, sans accents, racines, mots
  vides retirés).

### BM25

Méthodes : `entrainer(documents)`, `score_document(indice, termes_requete)`,
`rechercher(requete, nombre=5)`, `taille()`, `document(indice)`.

## Exemple

```frython
importer recherche_texte
index = recherche_texte.IndexTFIDF(["le chat dort", "le chien aboie", "geometrie calcule les aires"])
afficher(index.rechercher("aire d'un cercle", 2))
```

Démonstration : `frython bibliotheque/recherche_texte/demonstration.fy`.

Note : dans Frya, TF-IDF a été préféré à BM25, car son score borné (0 à 1) rend le seuil de
réponse plus simple à régler ; `BM25` reste disponible dans le paquet.
