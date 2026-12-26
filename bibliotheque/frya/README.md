# frya

Moteur de l'assistante conversationnelle **Frya**, écrit en **Frython pur**. Inspiré de Rasa
(compréhension d'intentions, entités, gestion du dialogue) et de LangChain (mémoire de
conversation). Le moteur ne contient aucun fait : toutes les connaissances viennent de
`donnees/connaissances.json`, les intentions d'un modèle entraîné (`classification_texte`) et
les formules de politesse de `donnees/reponses.json`. Sans source fiable, Frya s'abstient.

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

`frya.VERSION` vaut `"1.0.0"`.

`repondre(message)` retourne un dictionnaire :

| Clé | Signification |
|---|---|
| `reponse` | Texte de la réponse. |
| `intention` | Intention reconnue par le classifieur (10 classes). |
| `confiance` | Confiance de l'intention, ou score TF-IDF pour une réponse issue de la base. |
| `source` | Origine : `intention:<nom>`, identifiant de sujet (`frython_version`, `frya_memoire`...), `paquet:<nom>`, `attente` ou `abstention`. |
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

## Fonctionnement

1. Classifieur d'intentions (`classification_texte`) : question, salutation, état,
   remerciement, au revoir, suivi, mécontentement, confirmation, annulation, hors sujet.
2. Entités : 80 paquets fryfri avec alias ; noms ambigus gérés ; actions installer, retirer,
   créer, mettre à jour, exemple.
3. Recherche TF-IDF sur les 47 sujets vérifiés, avec seuil, garde de couverture et d'ancrage
   (la question doit nommer Frython, Frya, fryfri, un paquet, un exemple, ou s'adresser à Frya ;
   en relance contextuelle, le contexte tient lieu d'ancrage) et levée de deux ambiguïtés
   (Frya vs Frython).
4. Contexte : sujet courant, thème, paquet courant ; attente du nom d'un paquet ; relances
   (« Et un exemple ? », « Comment le désinstaller ? »).
5. Abstention : `abstention` vaut `Vrai` dès qu'aucune source fiable ne correspond.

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
