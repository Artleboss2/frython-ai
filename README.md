# frython-ai — Frya, une IA conversationnelle en Frython pur

**Frya** est une assistante conversationnelle écrite entièrement en **Frython**, le langage
français d'Arthur Godart (Artleboss2). Elle tient une conversation multi-tours sur un domaine
fermé et vérifié : **Frython**, le dépôt de paquets **fryfri** et le projet **frython-ai**.

Elle ne répond jamais avec un fait inventé : chaque réponse vient d'une base vérifiée
(`donnees/connaissances.json`, `donnees/reponses.json`). Quand aucune source fiable ne
correspond, elle **s'abstient** et le dit clairement. Aucune IA n'est parfaite : la fiabilité
vient ici du domaine fermé, de l'ancrage de la question, de la vérification et de l'abstention.

## Décision : petite IA locale, pas de Google Colab

Après analyse du matériel (Lenovo **i5-5300U**, **8 Go de RAM**, **pas de GPU**), le choix est
une **petite IA locale à domaine fermé**, entraînée sur ce PC en moins d'une minute. Un grand
modèle entraîné sur les GPU gratuits de Colab n'aurait pas pu tourner correctement sur ce PC
et n'offre aucune garantie contre les inventions. Le détail de la comparaison est dans
[`docs/DECISION.md`](docs/DECISION.md).

## Résultats mesurés (26 décembre 2026)

| Mesure | Résultat |
|---|---|
| Intentions (120 phrases tenues à l'écart) | **120 / 120 — 100 %** |
| Questions vérifiées (47 formulations tenues à l'écart) | **44 / 47 — 93,6 %** (3 refusées par la garde d'ancrage, voir ci-dessous) |
| Hors domaine (40 questions, abstention attendue) | **40 / 40 — 100 %** (dont 20 questions pièges proches du vocabulaire : « version de Windows », « installer Firefox », « paquets npm »...) |
| Scénarios multi-tours (11 scénarios, 44 tours) | **44 / 44 — 100 %** |
| Validation interne pendant l'entraînement (116 phrases, dont des phrases très courtes ambiguës) | 97 / 116 — 83,6 % |
| Entraînement local complet (779 exemples, 10 intentions) | **~55 s**, sans GPU, sans réseau |
| Taille du modèle d'intentions | ~266 Ko (JSON compact) |
| Démarrage de Frya (base + modèle + index) | ~7 à 9 s selon la charge |
| Réponse à un message | ~0,01 à 0,1 s |

L'évaluation reproductible est dans [`resultats/evaluation.json`](resultats/evaluation.json)
(commande `frython evaluer.fy`). Les 120 phrases d'intentions, les 47 questions et les 40
questions hors domaine sont tenues à l'écart de l'entraînement ; `outils/verifier_donnees.py`
le contrôle. Les scénarios multi-tours réutilisent forcément des formules courantes
(« bonjour », « merci », « annuler ») qui font partie de l'entraînement.

Pourquoi 44 / 47 questions ? La garde d'ancrage refuse une question qui ne nomme ni Frython,
ni Frya, ni fryfri, ni un paquet, et qui ne s'adresse pas à Frya. Trois formulations du jeu
d'évaluation sont dans ce cas (« comment se déroule l'entraînement du modèle ? », « pourquoi
ne pas entraîner un modèle géant sur colab ? », « où trouver la liste des options en ligne de
commande ? ») : Frya préfère s'abstenir. C'est le prix assumé de la prudence qui donne
40 / 40 en hors domaine.

## Démarrage rapide

Prérequis : **Frython 3.5.1** (commande `frython` dans le PATH). Lancer depuis la racine du dépôt.

```bash
# Discuter avec Frya dans le terminal
frython discuter.fy

# Afficher en plus l'intention, la confiance et la source de chaque réponse
frython discuter.fy --debug

# Réentraîner le modèle d'intentions (local, ~1 minute)
frython entrainer.fy

# Rejouer l'évaluation complète (objectifs : 90 % intentions/questions, 100 % hors domaine)
frython evaluer.fy

# Lancer les tests automatiques
frython tests/tests_frya.fy
```

Exemples de conversation :

```
Vous : Bonjour Frya !
Vous : Comment installer le paquet pytorch ?
Vous : Et un exemple ?
Vous : Comment le mettre à jour ?
Vous : Quelle est la version de Frython ?
Vous : Quelle est la version de Windows ?    (→ refus : hors domaine)
Vous : Quelle est la capitale de la France ? (→ refus : hors domaine)
```

## Structure du dépôt

```
frython-ai/
├── bibliotheque/                  # paquets Frython purs, réutilisables (comme fryfri)
│   ├── donnees_json/              # analyseur et générateur JSON (adapté de fryfri)
│   ├── traitement_texte/          # normalisation, mots vides, racinisation, caractéristiques
│   ├── recherche_texte/           # index TF-IDF et BM25 (inspirés de scikit-learn / rank_bm25)
│   ├── classification_texte/      # régression logistique multinomiale creuse (inspirée de scikit-learn)
│   └── frya/                      # moteur de dialogue (inspiré de Rasa / LangChain)
├── donnees/
│   ├── connaissances.json         # 47 sujets vérifiés + 80 paquets fryfri + 19 exemples
│   ├── reponses.json              # variantes de réponses des intentions de conversation
│   ├── intentions.json            # 779 phrases d'entraînement étiquetées (10 intentions)
│   └── evaluation.json            # 120 intentions, 47 questions, 40 hors domaine, 11 scénarios
├── modele/
│   ├── intentions.json            # modèle entraîné (poids, vocabulaire, classes)
│   └── rapport_entrainement.json  # rapport lisible de l'entraînement
├── resultats/evaluation.json      # dernier rapport d'évaluation complet
├── docs/                          # décision (locale vs Colab) et architecture
├── outils/                        # scripts Python de génération et de contrôle des données
├── tests/tests_frya.fy            # tests automatiques (paquets + conversation)
├── entrainer.fy                   # script d'entraînement local
├── evaluer.fy                     # script d'évaluation
└── discuter.fy                    # discussion en direct dans le terminal
```

Chaque paquet de `bibliotheque/` a un `README.md` et un `demonstration.fy` :
`frython bibliotheque/<paquet>/demonstration.fy`.

## Les paquets Frython

Tous les paquets sont dans `bibliotheque/` et s'importent directement depuis la racine du dépôt
(comme les paquets de fryfri).

| Paquet | Rôle | Inspiré de |
|---|---|---|
| `donnees_json` | JSON en Frython pur, parser optimisé (62 Ko en ~0,5 s) | module Python `json` |
| `traitement_texte` | accents, normalisation, mots vides, racinisation, mots-clés, n-grammes | NLTK, spaCy |
| `recherche_texte` | index TF-IDF, BM25, similarité cosinus | scikit-learn, rank_bm25 |
| `classification_texte` | régression logistique multinomiale creuse + évaluation | scikit-learn |
| `frya` | classifieur d'intentions + entités + contexte + attente + abstention | Rasa, LangChain |

`outils/` contient les scripts Python qui fabriquent et contrôlent les données (`generer_*`,
`verifier_donnees.py`) ; voir [`outils/README.md`](outils/README.md). Frya elle-même n'utilise
jamais Python à l'exécution.

## Comment Frya répond

1. **Intention** : un classifieur entraîné localement reconnaît l'intention du message parmi 10
   (question, salutation, état, remerciement, au revoir, suivi, mécontentement, confirmation,
   annulation, hors sujet).
2. **Entités** : les noms de paquets (80 paquets, alias et noms ambigus gérés) déclenchent une
   fiche, un exemple ou une action (installer, retirer, créer, mettre à jour).
3. **Recherche vérifiée** : un index TF-IDF retrouve le sujet de la base le plus proche. Une
   **garde de couverture et d'ancrage** refuse les questions trop éloignées de la base ou qui
   ne nomment aucun produit, paquet ou destinataire (« Comment installer Firefox ? »,
   « Quelle est la version de Windows ? »). En relance contextuelle (« Et un exemple ? »,
   « Comment le désinstaller ? »), le contexte tient lieu d'ancrage.
4. **Contexte** : Frya garde le sujet et le paquet en cours pour comprendre les relances et
   attend le nom du paquet quand la question le demande. Un refus hors domaine n'efface pas le
   paquet en cours.
5. **Abstention** : hors domaine ou sans correspondance fiable, Frya refuse d'inventer.

Détail complet : [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Entraînement local

`frython entrainer.fy` :

1. lit `donnees/intentions.json` (779 exemples) ;
2. mesure l'exactitude sur 15 % des exemples tenus à part (validation interne) ;
3. entraîne une régression logistique multinomiale par descente de gradient stochastique
   (80 itérations, 10 classes, ~3 000 caractéristiques, graine fixe 42) ;
4. entraîne le modèle final sur 100 % des exemples et écrit `modele/intentions.json`
   (JSON compact) et `modele/rapport_entrainement.json`.

Tout tient en quelques mégaoctets de RAM : aucun GPU, aucun réseau. Sur le Lenovo i5-5300U,
l'entraînement complet mesure environ 55 secondes.

## Ajouter une connaissance

1. Pour un nouveau sujet, ajouter une entrée dans `outils/generer_connaissances.py` (`id`,
   `theme`, `questions`, `mots_cles`, `reponse` vérifiée), puis régénérer :

   ```bash
   python outils/generer_connaissances.py CHEMIN_README_FRYFRI
   ```

   Le README de [fryfri](https://github.com/Artleboss2/fryfri) fournit la liste vérifiée des
   80 paquets. `donnees/connaissances.json` peut aussi être modifié à la main (format lisible).
2. Pour de nouvelles tournures d'intentions, ajouter des phrases dans
   `outils/extra_intentions.json` puis régénérer `donnees/intentions.json` :

   ```bash
   python outils/generer_intentions.py
   ```

3. Contrôler, entraîner, évaluer :

   ```bash
   python outils/verifier_donnees.py
   frython entrainer.fy
   frython evaluer.fy
   ```

## Limites

- Frya n'est **pas** un grand modèle de langue : elle ne génère pas de texte libre et ne
  répond que dans son domaine vérifié (Frython, fryfri, frython-ai).
- Elle ne connaît que ce qui est écrit dans sa base, datée du 26 décembre 2026.
- Une question sans aucun terme d'ancrage (ni produit, ni paquet, ni « tu/toi ») est refusée
  par prudence, même si elle concerne le domaine (« Comment fonctionne l'entraînement ? »).
  Reformuler avec « Frya » ou « Frython » donne la réponse.
- Une relance contextuelle qui change complètement de sujet peut encore viser le sujet
  précédent ; la garde de couverture limite ce risque sans l'annuler.
- Les fautes de frappe lourdes ne sont pas corrigées.
- Le rapport de validation interne (83,6 %) contient des phrases très courtes ambiguës
  (« annuler », « volontiers », « stop ») : le moteur les traite avec prudence (seuil de
  confiance et abstention), mais un classifieur statistique n'est jamais parfait.

## Licence

MIT — Copyright (c) 2026 Arthur Godart. Voir [`LICENSE`](LICENSE).
