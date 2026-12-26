# donnees_json

Analyseur et générateur JSON écrit en **Frython pur**, inspiré du module Python `json`.
Aucun appel Python, aucun module externe, aucun accès fichier ou réseau.

## Fonctions

| Fonction | Rôle |
|---|---|
| `analyser(texte)` | Transforme un texte JSON en listes, dictionnaires, chaînes, nombres, booléens ou `Rien`. |
| `formater(valeur, indentation=2)` | Produit un JSON indenté et lisible. |
| `vers_texte(valeur)` | Produit un JSON compact sur une seule ligne. |
| `valider(texte)` | Renvoie `Vrai` si le texte est un JSON valide, `Faux` sinon. |

## Prise en charge

- Objets `{...}`, tableaux `[...]`, chaînes avec échappements (`\"`, `\\`, `\n`, `\t`, `\uXXXX`...)
- Nombres entiers, décimaux et notation scientifique, `true`, `false`, `null`
- Refus des virgules finales, des zéros en tête et du texte après la valeur
- Erreurs explicites en français avec la position (`ErreurValeur`)

## Exemple

```frython
importer donnees_json

donnees = donnees_json.analyser('{"nom": "Alice", "scores": [12, 15]}')
afficher(donnees["nom"])
afficher(donnees_json.formater(donnees))
afficher(donnees_json.valider('{"ok": true}'))
```
