# frya

Moteur de l'assistante conversationnelle **Frya**, écrit en **Frython pur**. Inspiré de Rasa
(compréhension d'intentions, entités, gestion du dialogue) et de LangChain (mémoire de
conversation). Le moteur ne contient aucun fait : toutes les connaissances viennent de
`donnees/connaissances.json`, les intentions d'un modèle entraîné (`classification_texte`),
les formules de politesse de `donnees/reponses.json` et, en secours, des passages vérifiés de
`donnees/base_documentaire.json`. Sans source fiable, Frya s'abstient.

## API

```frython
importer fichiers, donnees_json, frya

connaissances = donnees_json.analyser(fichiers.lire_texte("donnees/connaissances.json"))
reponses = donnees_json.analyser(fichiers.lire_texte("donnees/reponses.json"))
modele = donnees_json.analyser(fichiers.lire_texte("modele/intentions.json"))

assistant = frya.Assistant(connaissances, modele, reponses)   # options facultatives
resultat = assistant.repondre("Comment installer le paquet pytorch ?")
afficher(resultat["reponse"])
assistant.reinitialiser()   # efface la mémoire de conversation
```

`frya.VERSION` vaut `"1.1.0"`.

`repondre(message)` retourne un dictionnaire :

| Clé | Signification |
|---|---|
| `reponse` | Texte de la réponse. |
| `intention` | Intention reconnue par le classifieur (10 classes). |
| `confiance` | Confiance de l'intention, ou score TF-IDF pour une réponse issue de la base. |
| `source` | Origine : `intention:<nom>`, identifiant de sujet (`frython_version`, `frya_memoire`...), `doc:<id>` (passage de documentation), `paquet:<nom>`, `attente` ou `abstention`. |
| `entite` | Nom du paquet concerné, ou `Rien`. |
| `abstention` | `Vrai` si Frya refuse de répondre faute de source fiable. |
| `termine` | `Vrai` après une formule d'au revoir. |

## Options

| Option | Défaut | Rôle |
|---|---|---|
| `seuil_intention` | 0.60 | Confiance minimale pour les intentions de conversation. |
| `seuil_hors_sujet` | 0.55 | Confiance minimale pour un refus hors sujet explicite. |
| `seuil_faq` | 0.30 | Score TF-IDF minimal pour répondre avec un sujet vérifié. |
| `couverture_min` | 0.55 | Part minimale des termes de la requête présents dans l'index (garde anti-hors-sujet). |
| `variantes` | `Vrai` | Alterne les formulations de politesse. |
| `thesaurus` | `"modele/thesaurus.json"` | Thésaurus facultatif (voisins sémantiques) ; `""` le désactive. |
| `poids_expansion` | 0.5 | Poids des voisins ajoutés par le thésaurus. |
| `marge_expansion` | 0.08 | Marge de score exigée quand seule la recherche étendue répond. |
| `base_documentaire` | `"donnees/base_documentaire.json"` | Base de documentation vérifiée, chargée au premier besoin ; `""` la désactive. |
| `seuil_doc` | 0.32 | Score TF-IDF minimal pour répondre avec un passage de documentation. |
| `couverture_doc_min` | 0.55 | Part minimale des termes présents dans l'index documentaire. |

Un fichier `thesaurus` ou `base_documentaire` absent ou invalide n'est pas une erreur : Frya
continue sans cette source.

## Fonctionnement

1. Classifieur d'intentions (`classification_texte`) : question, salutation, état,
   remerciement, au revoir, suivi, mécontentement, confirmation, annulation, hors sujet.
2. Entités : 80 paquets fryfri avec alias ; noms ambigus gérés ; actions installer, retirer,
   créer, mettre à jour, exemple.
3. Recherche TF-IDF sur les 47 sujets vérifiés, avec seuil, garde de couverture et d'ancrage
   (la question doit nommer Frython, Frya, fryfri, `fy`, un paquet, un exemple, associer
   `entrain` ou `colab` à un mot du domaine (`model`, `frya`, `frython`, `colab`/`entrain`),
   contenir « options en ligne de commande » / « aide en ligne de commande », ou s'adresser à
   Frya ; en relance contextuelle, le contexte tient lieu d'ancrage) et levée de deux
   ambiguïtés (Frya vs Frython).
4. Secours thésaurus : si la recherche directe n'est pas sûre, une recherche pondérée par les
   voisins du thésaurus est tentée ; son résultat n'est accepté que s'il dépasse le seuil de
   `marge_expansion` (0,08) et passe la garde.
5. Secours documentation : si aucun sujet vérifié ne répond (hors relance contextuelle), un
   passage de `base_documentaire.json` peut répondre avec la même garde ; `source` vaut alors
   `doc:<id>`.
6. Contexte : sujet courant, thème, paquet courant ; attente du nom d'un paquet ; relances
   (« Et un exemple ? », « Comment le désinstaller ? »). Un refus n'efface pas le paquet en
   cours ; seul « au revoir » efface le contexte. Après un refus, une relance contextuelle
   n'est acceptée que pour une action sur le paquet en cours ou un exemple : « Et sa version ? »
   après une question hors sujet s'abstient.
7. Abstention : `abstention` vaut `Vrai` dès qu'aucune source fiable ne correspond.

## Exemple de conversation

```
Vous : Comment installer un paquet ?
Frya : ... Quel paquet voulez-vous installer ?
Vous : geometrie
Frya : Pour installer le paquet geometrie depuis le dépôt fryfri : frython --install geometrie ...
Vous : Et un exemple ?
Frya : Voici un exemple vérifié pour le paquet geometrie : ...
Vous : Et comment le désinstaller ?
Frya : Pour désinstaller le paquet geometrie ... frython --retirer-paquet geometrie ...
```

Démonstration : `frython bibliotheque/frya/demonstration.fy` (depuis la racine du dépôt).
