# Démonstration EMDS World

## Consigne reçue

> J'insiste pour que tu ajoutes un court enregistrement vidéo de tous les tableaux de bord pour l'ensemble des acteurs, même sans test, juste pour faire un tour. Enfin, n'oublie pas de faire un test pour le chatbot et le côté IA.

Cette consigne a été exécutée pour de vrai : `demo_application_web.mp4` / `.webm` commencent maintenant par un **enregistrement d'écran réel** (~65 s à vitesse normale, ~52 s à la vitesse 1,25× appliquée à l'ensemble du fichier), piloté automatiquement (Playwright + Chromium) contre l'application, suivi du contenu vidéo original. Les fichiers d'origine (sans cet ajout, et la version à vitesse normale avant l'accélération) restent dans `demo/originals/`.

Enregistré en **thème clair** (l'application démarre en sombre par défaut ; le thème clair est forcé via `localStorage` avant le premier rendu) et encodé en haute qualité (H.264 CRF 14 / VP9 CRF 20, contre CRF 18/32 initialement) pour un rendu net du texte et des tableaux.

**Présentation** : le premier montage enchaînait les écrans sans aucun repère (on ne savait pas qui était connecté ni ce qu'on regardait). Refait avec une vraie mise en forme :
- un carton de titre d'ouverture (« EMDS World — tour des tableaux de bord... ») ;
- un carton de titre avant chaque rôle (Administrateur / Responsable Maintenance / Technicien) qui explique en une phrase ce que ce rôle peut voir — affiché **avant** la connexion et le tableau de bord du rôle, jamais en superposition par-dessus (un premier essai laissait le tableau de bord apparaître une fraction de seconde avant le carton) ;
- une étiquette persistante en bas à droite de l'écran (ex. « Admin · Reports & Exports ») qui nomme le rôle et la page à tout moment, positionnée pour ne jamais recouvrir le menu ou le bouton de chat.

**Fiabilité** : la première tentative montrait par intermittence une page bloquée sur son écran de chargement (« Loading workspace... »), y compris après un préchauffage des routes — le serveur de dev (`vite`) compile chaque page à la demande et pouvait rester lent de façon aléatoire. Corrigé à la racine en enregistrant contre un **build de production** (`npm run build` + `vite preview`, tout le JS déjà empaqueté) au lieu du serveur de dev : plus aucune compilation à la volée, donc plus de risque de spinner bloqué.

Contenu de ce nouveau segment (réellement navigué, pas simulé) :

1. **Admin** (`admin`/`admin`) — Dashboard, Factory Map, Suppliers, Reports, IoT Sim Console, Audit Log, Users.
2. **Manager / Responsable Maintenance** (`manager`/`manager`) — Dashboard, Scheduling, Equipment, Reports.
3. **Technicien** (`tech1`/`tech`) — Work Orders, Equipment, Inventory & Purchasing (pas de Dashboard, conformément à la restriction de rôle).
4. **Test réel du chatbot IA** : ouverture de l'assistant, clic sur « Show most at-risk machines » (appel réel à `/api/predictive/at-risk`), puis une vraie question tapée au clavier — « Quelles machines nécessitent une intervention prioritaire cette semaine et pourquoi ? » — envoyée à `/api/assistant/chat` et **réponse réelle du modèle Groq affichée à l'écran** (liste priorisée des interventions, cohérente avec les données du parc).

## Enregistrements

| Fichier | Contenu |
|---|---|
| `demo_application_web.mp4` / `.webm` | Tour réel des tableaux de bord (Admin/Manager/Technicien) + test réel du chatbot IA, puis prise en main de l'application web. |
| `demo_phone_app.mp4` / `.webm` | Prise en main de l'application mobile (Flutter). |
| `originals/` | Versions de `demo_application_web.*` avant l'ajout de ce segment. |

## Test fonctionnel réel — Chatbot & IA

En plus de la séquence filmée ci-dessus, les mêmes fonctionnalités ont été testées directement en API le 2026-09-15 (serveur local, utilisateur Admin authentifié) :

| Test | Requête | Résultat |
|---|---|---|
| Config. IA | `GET /api/assistant/status` | `{"configured": true}` — clé `GROQ_API_KEY` active. |
| Modèle prédictif | `GET /api/predictive/model-info` | Modèle ML entraîné, 1076 échantillons. |
| Classement des risques | `GET /api/predictive/at-risk?limit=5` | Classement cohérent (Compresseur d'Air AC-2000X en tête, 74,1 % de risque, classe *Critique*). |
| Chatbot — question FR | `POST /api/assistant/chat` | Réponse détaillée et correcte, basée sur les vraies données du parc. |
| Chatbot — suivi multi-tour, changement de langue (EN) | `POST /api/assistant/chat` avec historique | Bascule correctement en anglais, indique explicitement quand une donnée (MTBF) n'est pas disponible plutôt que d'inventer une valeur. |
| Sécurité | `POST /api/assistant/chat` sans jeton | `401 Unauthorized` — endpoint protégé. |

Conclusion : le chatbot IA (Groq) et le module de maintenance prédictive (scikit-learn) fonctionnent correctement en conditions réelles, aussi bien en API qu'à l'écran dans la vidéo.
