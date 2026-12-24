# Démonstration EMDS World

## Révision 7 — un peu plus de détails

> add a litel bit of details

En supprimant tout le temps 3 (révision 6), quelques actions qui n'étaient dupliquées nulle part ailleurs ont aussi disparu. Elles ont été rajoutées, en réutilisant les rôles déjà en scène (donc sans nouveau carton de titre par rôle), toujours avec de vraies actions :

1. **Suppression réelle d'une pièce en stock** (Admin, à la suite de l'ajustement de quantité déjà montré) — confirmation acceptée, la pièce disparaît réellement du catalogue (`DELETE /api/parts/{id}`).
2. **Plan d'usine interactif** (Admin) — vue 3D de l'atelier avec les machines positionnées en temps réel.
3. **Ajout d'un fournisseur réel** (Admin) — formulaire rempli et soumis pour de vrai (`POST /api/suppliers/`), le nouveau fournisseur apparaît dans la liste.
4. **Création d'un compte utilisateur réel** (Admin) — formulaire rempli et soumis pour de vrai (`POST /api/admin/users`), le nouveau compte apparaît dans la liste des utilisateurs.

Durée totale : **2 min 07 → 2 min 17**.

La version à deux temps sans ces actions (révision 6) est conservée dans `demo/originals/demo_application_web.revision6-two-parts.*`.

## Révision 6 — contenu répété entre le temps 2 et le temps 3

> betwin the 2 and the 3 i fell ther is something that It is repeated

Confirmé en inspectant le temps 3 ("prise en main de l'application web", contenu original) image par image : ce segment est en réalité un ancien tour de test qui **duplique** une bonne partie du temps 2 :
- Assistant IA : même classement des machines à risque + une question posée au chatbot (déjà montré en détail au temps 2).
- Checklist d'un ordre de travail : « Testing: Complete the Checklist » — même action que la clôture technicien du temps 2.
- Clôture d'un ordre de travail avec signature — identique à la clôture du temps 2.
- Console IoT Sim : même bouton « Simulate Overheating » que le temps 2.
- Fiche équipement + pourcentage prédictif : déjà montré au temps 2 sur le même type de machine.

Seuls Factory Map, l'ajout d'un fournisseur, la création d'un compte utilisateur et la suppression d'une pièce en stock n'étaient pas dupliqués. Plutôt que de découper finement ce vieux segment pour n'en garder que ces quelques actions (production moins soignée, sans cartons de titre ni étiquettes), **le temps 3 a été supprimé** : les temps 1 et 2 couvrent déjà la navigation par rôle et les actions réelles, avec une meilleure mise en forme. `demo_application_web.mp4` / `.webm` ne contiennent donc plus que deux temps :

1. **Vue générale par rôle** (~48 s, inchangé).
2. **Actions importantes avec tous les détails** (~78 s, inchangé).

Durée totale : **3 min 43 → 2 min 07**.

La version avec le contenu original (révision 5) reste conservée dans `demo/originals/demo_application_web.revision5-with-original-content.*` si une partie de ce contenu doit être récupérée.

## Révision 5 — ajustement de la vitesse

> make it 1.25 in speed

Le facteur d'accélération appliqué au segment "prise en main de l'application web" (temps 3) est passé de ×1,5 (révision 4) à **×1,25**, pour rester cohérent avec l'accélération utilisée ailleurs dans ce projet (le tour de la révision 1). Durée de ce segment : 120 s → 96 s (au lieu de 80 s en révision 4). Durée totale de `demo_application_web.mp4` / `.webm` : **3 min 27 → 3 min 43**.

La version à ×1,5 (révision 4) est conservée dans `demo/originals/demo_application_web.revision4-1.5x-original.*`.

## Révision 4 — retour du relecteur sur la révision 3

> mais la vidéo de 4 min c'est trop

La structure en trois temps de la révision 3 (vue générale → actions détaillées → prise en main) était la bonne, mais la durée totale (4 min 40) était trop longue. Deux temps ont été resserrés, le troisième (vue générale par rôle) reste inchangé :

1. **Vue générale par rôle** — inchangé, ~48 s.
2. **Actions importantes avec tous les détails** — mêmes actions qu'en révision 3 (rien n'a été supprimé), mais les pauses entre chaque étape ont été réduites d'environ 45 % : **111 s → 78 s**.
3. **Prise en main de l'application web** (contenu original) — accéléré ×1,5 (comme le tour l'avait été en révision 1) : **120 s → 80 s**.

Durée totale : **4 min 40 → 3 min 27**.

La version complète (non resserrée) de la révision 3 est conservée dans `demo/originals/demo_application_web.revision3-full-length.*`.

## Révision 3 — retour du relecteur sur la révision 2

> je n'ai pas aimé, il me la faut comme avant mais avec plus d'explications, comme au début je dois voir la vue générale pour chaque rôle et après les actions importantes avec tous les détails

La révision 2 remplaçait entièrement le tour général par le nouveau segment détaillé, ce qui faisait perdre le repère "qui est connecté, qu'est-ce que ce rôle voit" que donnait le tour d'origine. `demo_application_web.mp4` / `.webm` ont donc une structure en **trois temps** :

1. **Vue générale par rôle** (~48 s, contenu de la révision 1, sans le test chatbot qui est refait en détail ensuite) — Admin, puis Manager, puis Technicien, chacun avec un carton de titre et une étiquette de page, pour situer qui est connecté et ce que chaque rôle voit avant d'entrer dans le détail.
2. **Actions importantes avec tous les détails** (~111 s, contenu de la révision 2, détaillé plus bas) — mêmes rôles, mais cette fois de vraies actions exécutées et commentées pas à pas : assistant IA, création et clôture d'une intervention, simulation IoT, mouvement de stock, replanification par glisser-déposer.
3. **Prise en main de l'application web** (contenu original, inchangé).

L'ancienne révision 2 (détail seul, sans la vue générale en tête) est conservée dans `demo/originals/demo_application_web.revision2-deep-tour-first.*`, et la vue générale seule (le nouveau temps 1, extraite du tour de la révision 1 sans son test chatbot) dans `demo/originals/demo_application_web.general-tour-only.mp4`.

## Révision 2 — retour du relecteur

> Je valide la démo. Cependant, je vois encore principalement des captures d'écran accompagnées d'une très brève démonstration, ce qui ne m'a pas permis de bien comprendre certaines fonctionnalités.

La version précédente (segment de ~65 s, décrite ci-dessous) enchaînait les pages trop vite pour qu'on comprenne ce qui se passait réellement à l'écran. Le segment a été entièrement refait pour **exécuter de vraies actions** plutôt que de simplement visiter des pages, sans accélération cette fois (aucun facteur ×1,25 appliqué à ce nouveau segment — l'objectif est de ralentir, pas d'aller plus vite), avec des pauses tenues après chaque action pour laisser le temps de lire le résultat :

1. **Admin** — ouvre l'assistant IA, clique « Voir les machines les plus à risque » (vrai appel `/api/predictive/at-risk`), lit le classement, puis pose une vraie question au clavier et lit la réponse réelle du modèle Groq.
2. **Admin** — ouvre la fiche de la machine que l'IA vient de signaler (Compresseur d'Air AC-2000X, 74 % de risque), puis déclare une **intervention corrective urgente réelle** directement depuis cette fiche (`POST /api/equipments/{id}/unscheduled-maintenance`) : le formulaire est rempli et soumis pour de vrai, et l'application bascule immédiatement sur la fiche d'intervention créée (checklist réelle visible).
3. **Admin** — Console IoT Sim : observe les capteurs en direct puis déclenche une vraie anomalie (« Simulate Overheating ») ; un ordre de travail est réellement créé côté serveur et le capteur bascule en `ALERT`.
4. **Admin** — Stock & Achats : ajuste la quantité d'une pièce avec les boutons +/-, le nombre change en direct (vrai appel API à chaque clic).
5. **Manager** — Planification, vue semaine : reprogrammation d'un ordre de travail réel par glisser-déposer entre deux jours.
6. **Technicien** — Ordres de travail : ouvre un ordre de travail réellement assigné, coche chaque point de la checklist un par un (vrais appels `PATCH /checklist-item/{id}`), puis clôture l'intervention : nom du technicien, horaires, compte-rendu texte tapé au clavier, **signature dessinée à la souris**, soumission réelle (`POST /work-orders/{id}/close`, réponse `200 — Ordre de travail clôturé avec succès`).

Ce nouveau segment remplace l'ancien tour de ~65 s en tête de `demo_application_web.mp4` / `.webm` ; l'ancienne version (tour bref + contenu original) est conservée dans `demo/originals/demo_application_web.before-deep-tour.*`, et le nouveau segment seul (sans le contenu original qui le suit) dans `demo/originals/demo_application_web.deep-tour-only.mp4`.

## Consigne reçue (révision 1)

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
| `demo_application_web.mp4` / `.webm` | **Version publiée actuelle** (révision 7, ~2 min 17) : vue générale par rôle, puis actions importantes en détail (suppression de pièce, plan d'usine, ajout fournisseur, création utilisateur inclus). |
| `demo_phone_app.mp4` / `.webm` | Prise en main de l'application mobile (Flutter). |
| `originals/demo_application_web.revision6-two-parts.*` | Version publiée en révision 6 : mêmes deux temps, sans les 4 actions ajoutées en révision 7 (~2 min 07). |
| `originals/demo_application_web.revision5-with-original-content.*` | Version publiée en révision 5 : les trois temps, avec le temps 3 original (~3 min 43). |
| `originals/demo_application_web.revision4-1.5x-original.*` | Version publiée en révision 4 : temps 3 accéléré ×1,5 au lieu de ×1,25 (~3 min 27). |
| `originals/demo_application_web.revision3-full-length.*` | Version publiée en révision 3, avant resserrage (~4 min 40, mêmes trois temps mais sans accélération/coupe des pauses). |
| `originals/demo_application_web.general-tour-only.mp4` | Temps 1 seul (vue générale par rôle, révision 1 sans le test chatbot) — inchangé depuis la révision 3. |
| `originals/demo_application_web.deep-tour-only.mp4` | Temps 2 seul (actions importantes en détail, version de la révision 7 avec les 4 actions ajoutées, ~89 s). |
| `originals/demo_application_web.revision2-deep-tour-first.*` | Version publiée en révision 2 : détail seul (sans la vue générale) + contenu original. |
| `originals/demo_application_web.before-deep-tour.*` | Version publiée avant la révision 2 (tour bref de ~52 s, accéléré ×1,25, + contenu original). |
| `originals/demo_application_web.1x.*` / `demo_application_web.mp4` (sans suffixe) | Étapes antérieures (révision 1, voir plus bas) : version à vitesse normale avant accélération, et contenu original avant tout ajout de tour. |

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
