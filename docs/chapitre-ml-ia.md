# Machine Learning & Intelligence Artificielle

## 1. Concept clé : la maintenance prédictive

La GMAO intègre un module de **maintenance prédictive** : pour chaque équipement, le système estime
la probabilité qu'une panne (intervention de type *Corrective* ou *Urgente*) survienne dans les
**30 prochains jours**, à partir de l'historique réel des interventions et des checklists de cet
équipement — et non à partir de seuils fixés manuellement.

L'objectif métier est de faire basculer une partie de la maintenance corrective (subie, coûteuse,
génératrice d'arrêts machine) vers de la maintenance conditionnelle (anticipée), en priorisant les
équipements les plus à risque plutôt qu'en suivant uniquement un plan préventif calendaire.

Ce score de risque est ensuite exploité à deux endroits de l'application :
- une fiche de risque sur la page détail de chaque équipement (score, niveau, facteurs explicatifs) ;
- un assistant conversationnel (« Maintenance Assistant ») qui permet de l'interroger en langage
  naturel (« quel est le risque sur le compresseur C3 ? », « quelles sont les machines les plus à
  risque ? »).

## 2. Technologies utilisées

| Composant | Technologie | Rôle |
|---|---|---|
| Modèle de classification | `scikit-learn` — `RandomForestClassifier` | Estime la probabilité de panne à partir des variables d'historique |
| Préparation des données | `pandas` | Construction du jeu d'apprentissage à partir de la base SQL |
| Persistance du modèle | `joblib` | Sauvegarde/chargement du modèle entraîné sur disque |
| API | FastAPI (`backend/app/routers/predictive.py`) | Expose les prédictions au frontend |
| Interface | React + i18n (`frontend/src/components/Equipment.tsx`, `MaintenanceBot.tsx`) | Affiche le score et permet l'interrogation en langage naturel |

Le choix d'une forêt aléatoire (plutôt qu'un modèle plus complexe type réseau de neurones) est
délibéré : le volume de données disponible est celui d'une seule usine (quelques centaines
d'interventions), un modèle simple et robuste au surapprentissage est donc plus adapté qu'un modèle
à forte capacité qui nécessiterait beaucoup plus de données.

> Précision sur l'assistant conversationnel : dans sa version actuelle, il ne s'agit pas d'un LLM
> génératif, mais d'un composant de correspondance de texte (recherche de l'équipement cité dans la
> question) couplé au modèle prédictif ci-dessus pour formuler une réponse. Le concept d'IA du projet
> repose donc sur le modèle de classification, pas sur la génération de texte.

## 3. Méthodologie

### 3.1 Constitution du jeu de données (`_build_training_frame`)

Le jeu d'apprentissage n'est pas une simple table statique : il est reconstruit par **rejeu de
l'historique**. Pour chaque équipement ayant au moins 3 interventions, on parcourt son historique par
pas de 30 jours et, à chaque instant *t* (« snapshot »), on calcule :

- l'âge de la machine ;
- le temps écoulé depuis la dernière intervention / dernière panne ;
- le nombre d'interventions et de pannes sur les 90 et 180 derniers jours ;
- l'intervalle moyen entre pannes ;
- le taux d'anomalies relevées en checklist ;
- la catégorie de l'équipement (encodée en *one-hot*).

**Règle stricte de non-fuite temporelle (data leakage)** : seules les données antérieures à *t* sont
utilisées pour construire les variables à l'instant *t*. L'étiquette (0/1) associée à ce snapshot est
déterminée en regardant si une panne a eu lieu dans les 30 jours *suivants*. Cette construction
garantit que le modèle est évalué dans des conditions représentatives de son usage réel : prédire
l'avenir à partir du passé, jamais l'inverse.

### 3.2 Entraînement et repli heuristique

L'entraînement (`_train`) n'a lieu que si le jeu de données atteint un seuil minimal de qualité :
- au moins 40 échantillons au total (`MIN_TRAINING_SAMPLES`) ;
- au moins 5 échantillons positifs, c'est-à-dire au moins 5 cas de panne observés (`MIN_POSITIVE_SAMPLES`).

Tant que ce seuil n'est pas atteint pour l'usine considérée, le système utilise un **score heuristique
transparent** (pondération simple du nombre de pannes passées, de la régularité des pannes et du taux
d'anomalies en checklist) plutôt qu'un modèle statistique non fiable. Le champ `basis` renvoyé par
l'API (`ml_model` ou `heuristic`) rend cette bascule visible côté utilisateur, ce qui évite de
présenter une prédiction hasardeuse comme si elle était fiable.

### 3.3 Évaluation du modèle (validation croisée par découpage train/test)

Avant de déployer le modèle final, ses performances sont mesurées sur des données qu'il n'a jamais
vues, via un découpage stratifié **75 % apprentissage / 25 % test** (`_evaluate`,
`backend/app/core/predictive_maintenance.py`) :

1. Un modèle d'évaluation est entraîné uniquement sur le sous-ensemble d'apprentissage.
2. Ses prédictions sur le sous-ensemble de test sont comparées aux étiquettes réelles pour calculer :
   - **Exactitude (accuracy)** : proportion de prédictions correctes ;
   - **Précision** : parmi les machines annoncées à risque, proportion réellement tombées en panne ;
   - **Rappel (recall)** : parmi les machines réellement tombées en panne, proportion correctement
     détectées à l'avance — c'est l'indicateur le plus critique en maintenance prédictive, car un
     faux négatif (panne non anticipée) coûte plus cher qu'une fausse alerte ;
   - **Score F1** : moyenne harmonique précision/rappel ;
   - **AUC-ROC** (si les deux classes sont représentées dans le test).
3. Le découpage est **stratifié** (`stratify=labels`) pour conserver la même proportion de pannes
   dans le train et le test, malgré le déséquilibre naturel des classes (peu de pannes par rapport au
   nombre total de snapshots) — d'où également l'usage de `class_weight="balanced"` dans le modèle.
4. Une fois ces métriques mesurées, le modèle **final déployé** est réentraîné sur l'intégralité des
   données disponibles (train + test), afin de ne pas priver le modèle en production d'une partie de
   données déjà rares.

Ces métriques sont exposées via l'endpoint `GET /api/predictive/model-info` et affichées dans
l'interface (fiche équipement) sous le score de risque, pour donner une lecture honnête de la
fiabilité du modèle plutôt qu'un chiffre de risque non qualifié.

### 3.4 Restitution et explicabilité

Chaque prédiction est accompagnée des **facteurs contributifs** les plus importants
(`_top_factors`), dérivés des `feature_importances_` de la forêt aléatoire — ce qui permet à un
technicien de comprendre *pourquoi* une machine est jugée à risque (ex. : pannes rapprochées, taux
d'anomalies élevé) plutôt que de recevoir un score opaque.

## 4. Limites et pistes d'amélioration

- Le modèle est ré-entraîné à la demande (au premier appel si aucun modèle n'est en cache), sans
  planification de ré-entraînement périodique ni suivi de dérive des performances dans le temps.
- Les métriques de test reposent sur un split unique (pas de validation croisée à *k* plis), ce qui
  est acceptable vu le faible volume de données mais moins robuste statistiquement.
- L'assistant conversationnel pourrait être étendu avec un véritable modèle de langage pour
  généraliser au-delà de la simple reconnaissance du nom d'équipement.
