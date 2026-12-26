# Décision : petite IA locale ou grosse IA entraînée sur Google Colab ?

Date : 26 décembre 2026. Auteur : Arthur Godart. Projet : `frython-ai`.

## 1. La question posée

Faut-il :

- **Option A — petite IA locale** : un modèle compact, entraîné sur le Lenovo, qui tourne
  ensuite sur le Lenovo sans surcharger la machine ;
- **Option B — grosse IA sur Colab** : un plus gros modèle entraîné sur les GPU gratuits de
  Google Colab, avec des fichiers Colab soignés pour ne pas gaspiller les quotas ?

## 2. Contraintes réelles mesurées

| Contrainte | Valeur |
|---|---|
| Machine | Lenovo, processeur **Intel Core i5-5300U** (2 cœurs, 4 fils, 2015) |
| Mémoire | **8 Go de RAM** |
| GPU | **aucun** (graphique intégré Intel HD) |
| Réseau | facultatif ; Frya fonctionne hors ligne |
| Objectif de fiabilité | « sans se tromper » : pas d'invention, réponse vérifiée ou abstention |
| Parcours utilisateur | conversation complète dans le terminal, en Frython |

## 3. Comparaison des deux options

| Critère | Option A — petite IA locale | Option B — grosse IA sur Colab |
|---|---|---|
| Entraînement | ~55 s sur le Lenovo, 1 cœur suffit | minutes par session, dépend des quotas GPU gratuits (T4) |
| Utilisation après entraînement | immédiate sur le Lenovo | le modèle vit sur Colab ; impossible ou très lent sur 8 Go sans GPU |
| Risque d'invention (« hallucinations ») | maîtrisé : réponses issues d'une base vérifiée + abstention | élevé : un modèle génératif produit du texte plausible, pas garanti |
| Vérifiabilité | chaque réponse cite un sujet vérifié et un score | difficile : des milliards de paramètres |
| Empreinte disque | ~266 Ko pour le modèle, ~130 Ko de données | centaines de Mo à plusieurs Go |
| Dépendance externe | aucune (hors ligne, tout en Frython) | compte Google, GPU Colab, quotas, réseau |
| Respect de l'objectif « IA complète en Frython » | 100 % : tout est en Frython pur | l'entraînement utilise Python/PyTorch, pas Frython |
| Temps de mise au point | maîtrisé et testable localement | long, coûteux en quotas, difficile à déboguer |

## 4. Décision

**Option A : petite IA locale à domaine fermé, nommée Frya.**

Raisons principales :

1. **La machine ne peut pas faire tourner un grand modèle.** Avec 8 Go de RAM, un processeur
   de 2015 et aucun GPU, une grosse IA entraînée sur Colab ne serait pas utilisable sur le
   Lenovo. Les fichiers Colab auraient servi à créer un modèle que l'utilisateur n'aurait pas
   pu exécuter chez lui.
2. **« Sans se tromper » impose une architecture vérifiée.** Aucune IA n'est parfaite ; un
   modèle génératif ne peut pas garantir qu'il n'invente pas. Frya répond uniquement à partir
   d'une base vérifiée (47 sujets, 80 paquets, 19 exemples) et s'abstient quand la confiance
   est trop faible. C'est vérifiable par `frython evaluer.fy`.
3. **Tout est écrit en Frython pur.** Les cinq briques (JSON, traitement de texte, recherche
   TF-IDF, classification, moteur de dialogue) sont des paquets Frython dans `bibliotheque/`.
   Aucun appel Python, aucun GPU, aucun quota à gaspiller.
4. **L'entraînement tient dans une minute sur le Lenovo.** 779 exemples, 10 intentions, une
   régression logistique multinomiale : ~55 s mesurées, quelques mégaoctets de RAM.
5. **La conversation est complète** : intentions, entités, attente d'une précision, mémoire
   du sujet et du paquet en cours, relances, politesse, refus hors domaine, variantes de
   réponses. Les scénarios multi-tours réussissent 44 tours sur 44.

## 5. Ce qu'aurait impliqué l'option B (non retenue)

Si l'objectif avait été un vrai modèle génératif (répondre à tout, rédiger, traduire), il
aurait fallu :

- un jeu de données large et propre (non disponible ici) ;
- un entraînement sur GPU (Colab T4 ou A100), avec sauvegardes fréquentes pour ne pas perdre
  les quotas ;
- un format de modèle exportable et un moteur d'inférence capable de tourner en Frython ou
  sur le Lenovo — ce qui dépasse largement le cadre d'un PC portable sans GPU ;
- accepter des réponses non vérifiables et des erreurs possibles, contraire à l'objectif
  demandé.

Ces fichiers Colab n'ont pas été générés, car ils n'auraient pas servi l'objectif. Si le
besoin change (par exemple générer du texte libre), un projet séparé avec GPU dédié serait
plus réaliste.

## 6. Conséquences et limites assumées

- Frya est **experte de son domaine**, pas généraliste.
- Une question hors sujet est refusée proprement (40/40 au test, dont 20 questions pièges
  proches du vocabulaire : « version de Windows », « installer Firefox », « paquets npm »...).
- La garde d'ancrage (nom de produit, de paquet, ou 2e personne) et la garde de couverture
  (seuil 0,55) limitent les réponses hors sujet ; trois questions du domaine sans ancrage
  sont volontairement refusées (44/47 au test des questions vérifiées).
- Les chiffres d'évaluation sont reproductibles : `donnees/evaluation.json` est tenu à l'écart
  de l'entraînement et `resultats/evaluation.json` contient le détail complet.
