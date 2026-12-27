# frython-ai — Frya, une IA conversationnelle en Frython pur

**Frya** est une assistante conversationnelle écrite entièrement en **Frython**, le langage
français d'Arthur Godart (Artleboss2). Elle tient une conversation multi-tours sur un domaine
fermé et vérifié : **Frython**, le dépôt de paquets **fryfri** et le projet **frython-ai**.

Elle ne répond jamais avec un fait inventé : chaque réponse vient d'une base vérifiée
(`donnees/connaissances.json`, `donnees/reponses.json`, `donnees/base_documentaire.json`).
Quand aucune source fiable ne correspond, elle **s'abstient** et le dit clairement. Aucune IA
n'est parfaite : la fiabilité vient ici du domaine fermé, de l'ancrage de la question, de la
vérification et de l'abstention.

## Entraînement : local et Google Colab

Frya reste une **petite IA locale à domaine fermé** à l'exécution : elle tourne sur le Lenovo
(i5-5300U, 8 Go de RAM, sans GPU) et ne dépend d'aucun service extérieur. Pour l'entraînement,
en revanche, les GPU gratuits de **Google Colab** sont acceptés : le notebook
[`colab/frython_ai_colab.ipynb`](colab/frython_ai_colab.ipynb) installe **Frython 3.5.1**
depuis ses sources Rust, clone `frython-ai`, construit la grande base vérifiée, entraîne le
classifieur d'intentions et le thésaurus avec PyTorch, puis lance `frython evaluer.fy` et
`frython tests/tests_frya.fy`. Le même entraînement tourne sur le PC avec
`colab/entrainer_colab.py --device cpu`. La décision et ses raisons sont dans
[`docs/DECISION.md`](docs/DECISION.md).

## Résultats mesurés (26 décembre 2026)

| Mesure | Résultat |
|---|---|
| Intentions (120 phrases tenues à l'écart) | **120 / 120 — 100 %** |
| Questions vérifiées (47 formulations tenues à l'écart) | **47 / 47 — 100 %** |
| Hors domaine (43 questions, abstention attendue) | **43 / 43 — 100 %** (dont 23 questions pièges proches du vocabulaire : « version de Windows », « installer Firefox », « paquets npm », « entraînement sportif », « prix de Google Colab »...) |
| Scénarios multi-tours (11 scénarios, 44 tours) | **44 / 44 — 100 %** |
| Tests automatiques (`frython tests/tests_frya.fy`) | **58 / 58 — 100 %** |
| Validation interne pendant l'entraînement Colab (384 phrases, 15 %) | 373 / 384 — 97,1 % |
| Entraînement complet (2 556 exemples, 10 intentions, PyTorch, CPU) | quelques dizaines de secondes selon la charge (mesuré ~6 s pour les intentions, ~12 s pour le thésaurus) |
| Modèle d'intentions livré | ~262 Ko (JSON compact, 3 000 caractéristiques) |
| Thésaurus livré | ~60 Ko (2 533 mots, 1 469 mots avec voisins, 4 299 liens) |
| Grande base d'entraînement | 574 passages (118 documentation + 456 corpus), 580 Ko de texte, 3 422 questions synthétiques, 2 557 exemples d'intentions (2 556 utilisés après dédoublonnage) |
| Base documentaire lue par Frya | 115 passages vérifiés (70 Ko de texte) |
| Démarrage de Frya (base + modèle + thésaurus + index) | ~2 à 4 s selon la charge |
| Réponse à un message | ~0,01 à 0,1 s |

L'évaluation reproductible est dans [`resultats/evaluation.json`](resultats/evaluation.json)
(commande `frython evaluer.fy`). Les 120 phrases d'intentions, les 47 questions et les 40
questions hors domaine sont tenues à l'écart de l'entraînement ; `outils/verifier_donnees.py`
le contrôle. Les scénarios multi-tours réutilisent forcément des formules courantes
(« bonjour », « merci », « annuler ») qui font partie de l'entraînement.

Pourquoi 47 / 47 désormais ? La garde d'ancrage accepte trois ancrages de plus, propres au
domaine : les radicaux `entrain` (entraînement) et `colab` (Google Colab), **mais seulement
accompagnés d'un mot du domaine** (`model`, `frya`, `frython`, ou `colab`/`entrain`), et les
expressions « option(s) en ligne de commande » / « aide en ligne de commande », qui exigent une
couverture complète de la requête. Ces ancrages sont étroits : « comment entraîner mon chien à
la maison ? », « comment utiliser la ligne de commande sur Windows ? », « qu'est-ce que
l'entraînement sportif ? », « comment entraîner une IA à jouer aux échecs ? » et « combien
coûte Google Colab ? » restent refusés, comme les 43 questions hors domaine.

## Démarrage rapide

Prérequis : **Frython 3.5.1** (commande `frython` dans le PATH). Lancer depuis la racine du dépôt.

```bash
# Discuter avec Frya dans le terminal
frython discuter.fy

# Afficher en plus l'intention, la confiance et la source de chaque réponse
frython discuter.fy --debug

# Réentraîner le modèle local de base (779 exemples, ~1 minute, sans GPU)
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

## Obtenir une grosse base de données et entraîner les modèles

Les scripts de `outils/` construisent une grande base **vérifiée** à partir des dépôts
officiels `Artleboss2/frython` (tag `v3.5.1`) et `Artleboss2/fryfri`. Aucun compte, aucun
token : uniquement la bibliothèque standard Python (`urllib`, `tarfile`).

```bash
# 1. Télécharger les sources officielles dans sources/ (frython + fryfri)
python outils/collecter_sources.py

# 2. Construire la grande base et la base documentaire
python outils/generer_grande_base.py
#    -> donnees/grande_base.json      : 574 passages, 3 422 questions synthétiques,
#                                        2 557 exemples d'intentions augmentées
#    -> donnees/base_documentaire.json : 115 passages vérifiés de documentation.md + README.md

# 3. Entraîner le classifieur d'intentions et le thésaurus (GPU si disponible)
python colab/entrainer_colab.py --device auto --sortie colab_resultats

# 4. Installer les modèles et vérifier
cp colab_resultats/intentions.json modele/intentions.json
cp colab_resultats/thesaurus.json modele/thesaurus.json
frython evaluer.fy
```

Sur Google Colab, le notebook `colab/frython_ai_colab.ipynb` enchaîne tout, y compris
l'installation de Rust et la compilation de **Frython 3.5.1** (`frython` est ensuite utilisé
pour `evaluer.fy`, les tests et `discuter.fy`). Voir [`colab/README.md`](colab/README.md) et
[`outils/README.md`](outils/README.md).

## Structure du dépôt

```
frython-ai/
├── bibliotheque/                  # paquets Frython purs, réutilisables (comme fryfri)
│   ├── donnees_json/              # analyseur et générateur JSON (adapté de fryfri)
│   ├── traitement_texte/          # normalisation, mots vides, racinisation, caractéristiques
│   ├── recherche_texte/           # index TF-IDF (dont recherche pondérée) et BM25
│   ├── classification_texte/      # régression logistique multinomiale creuse
│   └── frya/                      # moteur de dialogue (garde, thésaurus, base documentaire)
├── donnees/
│   ├── connaissances.json         # 47 sujets vérifiés + 80 paquets fryfri + 19 exemples
│   ├── reponses.json              # variantes de réponses des intentions de conversation
│   ├── intentions.json            # 779 phrases d'entraînement étiquetées (10 intentions)
│   ├── evaluation.json            # 120 intentions, 47 questions, 43 hors domaine, 11 scénarios
│   ├── grande_base.json           # 574 passages + intentions augmentées (généré)
│   └── base_documentaire.json     # 115 passages vérifiés de la documentation (généré)
├── modele/
│   ├── intentions.json            # modèle entraîné par colab/entrainer_colab.py
│   ├── thesaurus.json             # voisins sémantiques (word2vec skip-gram)
│   └── rapport_entrainement.json  # rapport lisible du modèle livré
├── colab/
│   ├── frython_ai_colab.ipynb     # notebook Colab : installe Frython 3.5.1, entraîne, évalue
│   ├── entrainer_colab.py         # entraînement PyTorch (intentions + thésaurus)
│   └── README.md
├── resultats/evaluation.json      # dernier rapport d'évaluation complet
├── docs/                          # décision et architecture
├── outils/                        # collecte des sources, grande base, contrôle des données
├── tests/tests_frya.fy            # tests automatiques (paquets + conversation, 58 tests)
├── entrainer.fy                   # entraînement local de base
├── evaluer.fy                     # évaluation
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
| `recherche_texte` | index TF-IDF, recherche pondérée, BM25, similarité cosinus | scikit-learn, rank_bm25 |
| `classification_texte` | régression logistique multinomiale creuse + évaluation | scikit-learn |
| `frya` | classifieur d'intentions + entités + contexte + attente + abstention | Rasa, LangChain |

`outils/` contient les scripts Python qui fabriquent et contrôlent les données (`generer_*`,
`collecter_sources.py`, `verifier_donnees.py`) ; voir [`outils/README.md`](outils/README.md).
`colab/entrainer_colab.py` entraîne les modèles avec PyTorch. Frya elle-même n'utilise jamais
Python à l'exécution.

## Comment Frya répond

1. **Intention** : un classifieur entraîné reconnaît l'intention du message parmi 10
   (question, salutation, état, remerciement, au revoir, suivi, mécontentement, confirmation,
   annulation, hors sujet).
2. **Entités** : les noms de paquets (80 paquets, alias et noms ambigus gérés) déclenchent une
   fiche, un exemple ou une action (installer, retirer, créer, mettre à jour).
3. **Recherche vérifiée** : un index TF-IDF retrouve le sujet de la base le plus proche. Une
   **garde de couverture et d'ancrage** refuse les questions trop éloignées de la base ou qui
   ne nomment aucun produit, paquet, destinataire, exemple, entraînement/Colab accompagné d'un
   mot du domaine, ou expression « options en ligne de commande » (« Comment installer
   Firefox ? », « Quelle est la version de Windows ? », « Combien coûte Google Colab ? »).
   En relance contextuelle (« Et un exemple ? », « Comment le désinstaller ? »), le contexte
   tient lieu d'ancrage.
4. **Thésaurus (secours)** : si la recherche directe ne donne rien de sûr, Frya essaie une
   seconde recherche étendue par les voisins du thésaurus (`modele/thesaurus.json`, poids 0,5).
   Elle n'accepte ce résultat que s'il dépasse le seuil normal de 0,08 : le thésaurus peut
   trouver un sujet de plus sans dégrader les réponses.
5. **Documentation (secours)** : si aucun sujet vérifié ne répond, Frya cherche dans les 115
   passages de `donnees/base_documentaire.json` (documentation officielle), avec la même garde
   et un score minimal de 0,32. La réponse cite le fichier et le titre du passage.
6. **Contexte** : Frya garde le sujet et le paquet en cours pour comprendre les relances et
   attend le nom du paquet quand la question le demande. Un refus hors domaine n'efface pas le
   paquet en cours ; après un refus, une relance ne réutilise le contexte que pour une action
   sur ce paquet ou un exemple (« Comment le désinstaller ? »), pas pour un autre sujet
   (« Et sa version ? » s'abstient).
7. **Abstention** : hors domaine ou sans correspondance fiable, Frya refuse d'inventer.

Détail complet : [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Entraînement

Deux chemins, même format de modèle (`frython-ai/classifieur-texte`, version 1) :

- **Local de base** — `frython entrainer.fy` : lit `donnees/intentions.json` (779 exemples),
  régression logistique multinomiale par descente de gradient stochastique (80 itérations,
  taux 0,5, 10 classes, ~3 000 caractéristiques, graine 42), ~55 s sur le Lenovo, sans GPU ni
  réseau. Écrit `modele/intentions.json` et `modele/rapport_entrainement.json`.
- **Complet (Colab ou PC)** — `python colab/entrainer_colab.py` : lit `donnees/grande_base.json`
  (2 556 exemples utilisés sur 2 557, 10 classes, 3 000 caractéristiques), entraîne avec
  PyTorch (Adam, 30 itérations, taux 0,05, L2 1e-4, validation interne 15 %) puis entraîne un
  thésaurus word2vec skip-gram (dimension 64, fenêtre 4, 10 itérations) sur les 574 passages
  (2 533 mots, 1 469 avec voisins).
  Écrit `intentions.json`, `thesaurus.json` et `rapport_entrainement_colab.json` dans le
  dossier de sortie. Sur Google Colab, le GPU accélère l'entraînement ; le résultat est le même
  qu'en CPU.

Le modèle livré dans `modele/intentions.json` et le thésaurus `modele/thesaurus.json` viennent
du second chemin (mesures ci-dessus). `frython entrainer.fy` reste disponible pour un
réentraînement local rapide du modèle de base.

## Ajouter une connaissance

1. Pour un nouveau sujet, ajouter une entrée dans `outils/generer_connaissances.py` (`id`,
   `theme`, `questions`, `mots_cles`, `reponse` vérifiée), puis régénérer :

   ```bash
   python outils/generer_connaissances.py CHEMIN_README_FRYFRI
   ```

   Le README de [fryfri](https://github.com/Artleboss2/fryfri) fournit la liste vérifiée des
   80 paquets. `donnees/connaissances.json` peut aussi être modifié à la main (format lisible).
2. Pour de nouvelles tournures d'intentions, ajouter des phrases dans
   `outils/extra_intentions.json` ou dans les générateurs de `outils/generer_grande_base.py`,
   puis régénérer `donnees/intentions.json` / `donnees/grande_base.json`.
3. Pour la documentation, rien à écrire à la main : `outils/collecter_sources.py` puis
   `outils/generer_grande_base.py` extraient les passages vérifiés (`donnees/base_documentaire.json`).
4. Contrôler, entraîner, évaluer :

   ```bash
   python outils/verifier_donnees.py
   python colab/entrainer_colab.py --device cpu --sortie colab_resultats   # ou frython entrainer.fy
   frython evaluer.fy
   ```

## Limites

- Frya n'est **pas** un grand modèle de langue : elle ne génère pas de texte libre et ne
  répond que dans son domaine vérifié (Frython, fryfri, frython-ai).
- Elle ne connaît que ce qui est écrit dans sa base, datée du 26 décembre 2026.
- Une question sans aucun terme d'ancrage (ni produit, ni paquet, ni « tu/toi », ni
  entraînement/Colab accompagné d'un mot du domaine, ni « options en ligne de commande ») est
  refusée par prudence, même si elle concerne le domaine (« Comment fonctionne un algorithme
  de tri ? »). Un mot du domaine seul ne suffit pas : « entraînement sportif » ou « Combien
  coûte Google Colab ? » sont refusés. Reformuler avec « Frya » ou « Frython » donne la
  réponse.
- Le thésaurus est appris sur un corpus de 580 Ko : ses voisins sont parfois bruités. C'est
  pourquoi il ne sert qu'en secours, avec une marge de score ; l'option `"thesaurus": ""`
  le désactive complètement.
- La base documentaire est un secours : elle ne répond que si aucun sujet vérifié ne correspond,
  et peut renvoyer un passage voisin plutôt que le passage idéal (ex. « Comment déclarer une
  variable en Frython ? » reste traitée par le sujet vérifié `frython_afficher`).
- Une relance contextuelle qui change complètement de sujet peut encore viser le sujet
  précédent ; la garde de couverture limite ce risque sans l'annuler.
- Les fautes de frappe lourdes ne sont pas corrigées.

## Licence

MIT — Copyright (c) 2026 Arthur Godart. Voir [`LICENSE`](LICENSE).
