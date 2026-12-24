# Rapport de Projet de Fin d’Année — EMDS World

## Introduction générale

La maintenance industrielle représente un levier essentiel de disponibilité, de sécurité et de performance. Une panne non anticipée peut interrompre une ligne de production, mobiliser plusieurs techniciens, générer une consommation urgente de pièces de rechange et provoquer des pertes importantes. Malgré cet enjeu, de nombreuses organisations continuent de suivre leurs équipements au moyen de feuilles de calcul, de documents papier et d’échanges informels. Cette fragmentation rend l’historique difficile à exploiter, ralentit la prise de décision et limite la mesure des indicateurs de performance.

Le projet **EMDS World** répond à ce besoin par la conception et la réalisation d’une plateforme de Gestion de Maintenance Assistée par Ordinateur (GMAO/CMMS). La solution centralise les équipements, les ordres de travail, les plannings, les stocks, les fournisseurs, les alertes et les rapports. Elle propose une application web, une application mobile, une API sécurisée, un fonctionnement local avec SQLite, une compatibilité PostgreSQL, une synchronisation cloud optionnelle et plusieurs modes de déploiement.

La problématique principale peut être formulée ainsi : **comment concevoir une plateforme de maintenance industrielle centralisée, sécurisée, traçable et utilisable sur le terrain, capable de fonctionner localement tout en restant évolutive vers le cloud, l’IoT et l’analyse prédictive ?**

L’objectif général est de fournir aux administrateurs, responsables maintenance et techniciens un outil commun couvrant le cycle de vie complet de la maintenance. Les objectifs spécifiques sont la réduction des arrêts non planifiés, l’amélioration du suivi préventif, la maîtrise du stock, la traçabilité des interventions et la disponibilité d’indicateurs fiables.

### Structure du rapport

Le rapport est organisé en quatre chapitres. Le premier présente le contexte, la problématique et les besoins. Le deuxième étudie les concepts et solutions existantes. Le troisième expose la conception, l’architecture, les acteurs, les données et les choix technologiques. Le quatrième décrit le développement, les interfaces, les tests, les résultats, les difficultés et les limites. Une conclusion générale synthétise les apports et propose les perspectives d’évolution.

## Chapitre 1 — Contexte et problématique

### Introduction du chapitre

Ce chapitre situe le projet dans son environnement industriel. Il présente les insuffisances des méthodes traditionnelles, identifie les utilisateurs concernés et formalise les objectifs fonctionnels et non fonctionnels de la plateforme.

### 1.1 Contexte de la maintenance industrielle

Une installation industrielle regroupe des machines de production, des utilités, des moyens de manutention, des équipements électriques et des dispositifs de sécurité. Chaque actif possède un cycle de vie, des exigences d’entretien, une criticité, des pièces compatibles et un historique d’événements. La maintenance doit coordonner ces informations avec les compétences humaines, les disponibilités, les budgets et les contraintes de production.

La maintenance corrective intervient après l’apparition d’une panne. La maintenance préventive repose sur des périodicités ou des seuils. La maintenance prédictive exploite l’évolution de mesures telles que la température, la vibration, la pression ou le niveau d’huile. Une GMAO moderne doit permettre à ces stratégies de coexister et de partager les mêmes référentiels.

### 1.2 Problématique

L’analyse du besoin a mis en évidence les difficultés suivantes :

- informations techniques dispersées et parfois obsolètes ;
- absence d’historique complet par équipement ;
- planification manuelle des interventions ;
- manque de visibilité sur les ordres assignés aux techniciens ;
- checklists papier difficiles à archiver et contrôler ;
- réaction tardive aux ruptures de stock ;
- difficulté de calculer le MTBF, le MTTR, la disponibilité et les coûts ;
- faible traçabilité des modifications et décisions ;
- outils peu adaptés aux téléphones utilisés sur le terrain ;
- dépendance à Internet incompatible avec certains environnements d’usine.

Le système doit donc unifier les données sans rendre l’organisation dépendante d’un service distant. Il doit également appliquer des droits précis, produire des preuves d’exécution et rester simple à déployer.

### 1.3 Objectifs

#### 1.3.1 Objectif général

Concevoir et développer une plateforme complète de gestion de maintenance permettant de planifier, exécuter, contrôler et analyser les opérations industrielles depuis une interface web ou mobile.

#### 1.3.2 Objectifs spécifiques

1. Constituer un référentiel détaillé des équipements.
2. Gérer les maintenances préventives, correctives, prédictives et urgentes.
3. Organiser les affectations au moyen d’un calendrier hebdomadaire et de plans annuels.
4. Numériser les checklists, mesures, photos et signatures.
5. Gérer les pièces de rechange, seuils, fournisseurs et commandes.
6. Automatiser les alertes de panne et de stock bas.
7. Fournir des tableaux de bord et des exports fiables.
8. Sécuriser l’accès par authentification et rôles.
9. Garantir un fonctionnement local et une synchronisation cloud optionnelle.
10. Préparer l’intégration future de capteurs et de modèles prédictifs.

### 1.4 Acteurs du système

| Acteur | Responsabilités principales |
|---|---|
| Administrateur | Gestion des utilisateurs, sécurité, audit, sauvegardes, clés IoT et configuration. |
| Responsable maintenance | Gestion des équipements, plans, ordres, techniciens, stocks, fournisseurs et rapports. |
| Technicien | Consultation des travaux assignés, exécution des checklists, saisie des mesures et clôture. |
| Système IoT | Transmission de télémétrie et création d’alertes lorsque des seuils sont dépassés. |
| Service cloud | Réplication optionnelle des données locales pour centralisation et continuité. |

### 1.5 Besoins fonctionnels

Les besoins fonctionnels couvrent l’authentification, le tableau de bord, les équipements, la maintenance, le calendrier, la carte d’usine, l’inventaire, les fournisseurs, les notifications, l’IoT, les exports et l’administration. Chaque domaine doit être cohérent avec les autres. Par exemple, la clôture d’un ordre doit actualiser l’historique de l’équipement, consommer les pièces utilisées, enregistrer une trace d’audit et alimenter les indicateurs.

### 1.6 Besoins non fonctionnels

- **Sécurité :** mots de passe hachés, jetons JWT, contrôle RBAC, révocation de sessions et 2FA optionnelle.
- **Disponibilité :** utilisation locale possible avec SQLite et package Windows.
- **Performance :** chargement différé des écrans et requêtes API structurées.
- **Portabilité :** navigateur, Android, iOS, Docker et Windows.
- **Maintenabilité :** séparation en composants, routeurs, schémas, modèles et services.
- **Traçabilité :** journal d’audit et rapports de clôture.
- **Évolutivité :** compatibilité PostgreSQL, Supabase et API REST documentée.
- **Accessibilité :** interface responsive, libellés explicites et réduction des animations.

### Conclusion du chapitre

Le besoin ne se limite pas à une liste d’équipements. Il exige une plateforme transversale reliant les actifs, les personnes, les plannings, les stocks et les décisions. Les exigences identifiées orientent l’étude des solutions et technologies présentée dans le chapitre suivant.

## Chapitre 2 — État de l’art

### Introduction du chapitre

Ce chapitre présente les concepts fondamentaux des GMAO, les approches existantes et les technologies pouvant répondre aux exigences d’EMDS World.

### 2.1 Concepts fondamentaux

Une GMAO est un système d’information destiné à structurer les opérations de maintenance. Elle associe des référentiels d’actifs à des demandes, des ordres de travail, des ressources, des pièces et des indicateurs. Le **MTBF** mesure le temps moyen entre deux pannes. Le **MTTR** mesure le temps moyen nécessaire à la réparation. La disponibilité compare le temps utile au temps total prévu. L’**OEE/TRS** combine disponibilité, performance et qualité.

Le QR Code simplifie l’identification d’une machine : le technicien scanne l’étiquette et accède directement à la fiche correspondante. La télémétrie IoT complète cette approche en remontant des mesures. Une valeur critique peut déclencher une notification ou un ordre de travail.

### 2.2 Analyse des solutions existantes

| Critère | Tableurs et papier | GMAO SaaS classique | EMDS World |
|---|---|---|---|
| Centralisation | Faible | Élevée | Élevée |
| Fonctionnement sans Internet | Oui, mais fragmenté | Souvent limité | Local-first |
| Personnalisation | Manuelle | Dépend de l’offre | Code et API maîtrisés |
| Traçabilité | Faible | Élevée | Audit, rapports et signatures |
| Mobile | Limitée | Généralement disponible | Application dédiée |
| Maîtrise des données | Locale mais désorganisée | Hébergeur tiers | SQLite/PostgreSQL + cloud optionnel |
| Coût d’évolution | Temps humain important | Abonnement/licences | Développement maîtrisé |

Les solutions commerciales telles que MaintainX, UpKeep, Limble ou Fiix offrent des fonctionnalités avancées mais imposent souvent un modèle SaaS et une dépendance à l’infrastructure de l’éditeur. EMDS World se positionne comme une solution adaptable, déployable localement et conçue autour des processus de l’organisation.

### 2.3 Étude des technologies backend

FastAPI, Django, Flask et Node.js peuvent exposer une API REST. FastAPI a été retenu pour son typage, sa validation Pydantic, ses performances et sa documentation OpenAPI automatique. SQLAlchemy fournit une abstraction compatible avec SQLite et PostgreSQL. Cette combinaison permet de démarrer simplement tout en conservant une trajectoire vers un déploiement centralisé.

### 2.4 Étude des technologies frontend et mobile

React et TypeScript facilitent la construction d’interfaces modulaires. Vite accélère le développement et produit des bundles optimisés. React Native avec Expo permet de réutiliser les principes React sur Android et iOS, avec accès au scanner QR, à la caméra et à la signature tactile.

### 2.5 Sécurité et exploitation

L’authentification JWT est adaptée à une API consommée par plusieurs clients. Le contrôle RBAC applique les autorisations selon le rôle. Le TOTP ajoute un second facteur optionnel. Docker facilite la reproductibilité, tandis que les health checks permettent de détecter une API ou une base indisponible. GitHub Actions automatise les tests et les builds.

### 2.6 Positionnement d’EMDS World

EMDS World combine quatre caractéristiques : couverture fonctionnelle étendue, fonctionnement local, clients web/mobile et ouverture vers l’IoT. Le choix n’est pas de reproduire toutes les fonctions d’une suite commerciale, mais de fournir un socle maîtrisé, traçable et évolutif.

### Conclusion du chapitre

L’état de l’art confirme la pertinence d’une architecture web moderne associée à un backend Python et à une base relationnelle. Le chapitre suivant décrit la conception retenue pour traduire ces principes en système cohérent.

## Chapitre 3 — Conception et architecture du système

### Introduction du chapitre

Ce chapitre détaille la conception fonctionnelle, l’architecture technique, le modèle de données, les flux principaux et les choix technologiques.

### 3.1 Architecture générale

La solution suit une architecture client-serveur. Le frontend web et l’application mobile communiquent avec l’API FastAPI au format JSON. L’API applique les règles métier et utilise SQLAlchemy pour accéder à SQLite ou PostgreSQL. Un worker peut répliquer les données vers Supabase. Le backend peut également servir le frontend compilé dans le package Windows.

```text
Navigateur React ─┐
                  ├── REST / JWT ── FastAPI ── SQLAlchemy ── SQLite/PostgreSQL
Application Expo ─┘                    │                    │
                                      ├── Rapports PDF/XLSX
                                      ├── Notifications/SMTP
                                      ├── WebSocket IoT
                                      └── Synchronisation Supabase optionnelle
```

### 3.2 Séparation des couches

- **Présentation :** composants React et écrans React Native.
- **Communication :** services API, sérialisation JSON et authentification.
- **Contrôleurs :** routeurs FastAPI organisés par domaine.
- **Métier :** fonctions CRUD, calculs, notifications et automatisations.
- **Validation :** schémas Pydantic.
- **Persistance :** modèles SQLAlchemy et moteur de base de données.
- **Services transverses :** sécurité, logs, e-mail, fichiers, sauvegarde et synchronisation.

Cette séparation limite le couplage et facilite la maintenance. Les écrans n’accèdent jamais directement à la base. Les routeurs délèguent les opérations réutilisables à la couche métier.

### 3.3 Modèle de données

Les entités centrales sont `User`, `Role`, `Equipment`, `WorkOrder`, `ChecklistItem`, `SparePart`, `Supplier`, `PurchaseOrder`, `Notification` et `AuditLog`. Les équipements appartiennent à des catégories, départements et emplacements. Un ordre de travail concerne un équipement et peut être affecté à un technicien. Les pièces peuvent être liées aux équipements et consommées pendant une intervention.

| Entité | Rôle dans le système |
|---|---|
| User / Role | Identité, profil et autorisations. |
| Equipment | Référentiel des actifs et informations techniques. |
| WorkOrder | Planification, exécution et clôture d’une intervention. |
| ChecklistItem | Action, mesure, résultat ou signature à réaliser. |
| SparePart | Stock, seuils, emplacement et compatibilité. |
| Supplier | Coordonnées, performance et historique d’achats. |
| PurchaseOrder | Approvisionnement et suivi de statut. |
| Notification | Alerte adressée à un utilisateur ou un rôle. |
| AuditLog | Preuve des opérations sensibles. |

### 3.4 Cas d’utilisation principaux

L’administrateur configure les comptes, consulte l’audit, gère la sécurité et lance les sauvegardes. Le responsable crée les équipements, importe les données, définit les plans, affecte les techniciens et suit les indicateurs. Le technicien scanne un QR Code, consulte son ordre, complète la checklist, saisit des mesures et signe la clôture. Le système détecte les stocks bas et les valeurs IoT critiques.

### 3.5 Flux d’une intervention

1. Création manuelle, génération préventive ou déclenchement IoT.
2. Association à un équipement, une priorité et une date.
3. Affectation à un technicien.
4. Consultation dans le calendrier et sur mobile.
5. Exécution des points de contrôle.
6. Enregistrement des mesures, commentaires, pièces et photos.
7. Signature et clôture.
8. Mise à jour de l’historique, des stocks, des notifications et des indicateurs.

### 3.6 Conception de la sécurité

Les mots de passe sont hachés avec PBKDF2. Après authentification, le serveur délivre un JWT contenant l’utilisateur et l’identifiant de session. Les dépendances FastAPI vérifient le jeton, la révocation et le rôle. En production, l’application refuse de démarrer si la clé secrète par défaut n’a pas été remplacée. Le 2FA TOTP peut être activé par utilisateur.

### 3.7 Conception local-first

SQLite est utilisé pour le fonctionnement autonome. Cette base ne nécessite pas de serveur séparé et convient au package Windows. PostgreSQL est prévu pour les déploiements multi-utilisateurs centralisés. La synchronisation Supabase est optionnelle : elle ne doit pas bloquer le fonctionnement local lorsqu’Internet est indisponible.

### 3.8 Choix technologiques

| Composant | Technologie | Justification |
|---|---|---|
| API | FastAPI | Performance, typage et documentation Swagger. |
| ORM | SQLAlchemy | Portabilité SQLite/PostgreSQL. |
| Validation | Pydantic | Contrats d’API fiables. |
| Web | React 19 + TypeScript | Composants, typage et écosystème. |
| Build web | Vite | Rapidité et optimisation. |
| Mobile | React Native + Expo | Android/iOS et accès aux fonctions terrain. |
| Rapports | ReportLab + OpenPyXL | PDF et Excel natifs. |
| Sécurité | JWT + PBKDF2 + TOTP | Authentification multi-client et 2FA. |
| Déploiement | Docker + PyInstaller | Serveur reproductible et application Windows. |
| CI | GitHub Actions | Tests et builds automatiques. |

### 3.9 Arborescence du projet

```text
emds-world/
├── backend/              API FastAPI, modèles, routeurs, tests et rapports
├── frontend/             application React/TypeScript et PWA
├── mobile/               application React Native/Expo
├── docs/                 architecture, schéma, manuel et rapports
├── tools/                scripts de build et génération documentaire
├── .github/workflows/    intégration continue
├── docker-compose.yml    orchestration des services
└── README.md             démarrage et présentation
```

### Conclusion du chapitre

L’architecture choisie offre un compromis entre simplicité locale et capacité d’évolution. Les responsabilités sont séparées, les données restent relationnelles et les clients partagent une API sécurisée.

## Chapitre 4 — Développement, validation et résultats

### Introduction du chapitre

Ce chapitre décrit la réalisation, les principaux modules, les interfaces, les contrôles de qualité et les résultats obtenus.

### 4.1 Environnement de développement

Le backend est développé en Python avec FastAPI. Le frontend utilise React, TypeScript et CSS natif. L’application mobile repose sur Expo. Git assure le versionnement. SQLite fournit les données locales et PostgreSQL est disponible avec Docker. Les builds sont automatisés par npm, PyInstaller, Expo/EAS et GitHub Actions.

### 4.2 Fonctionnalités réalisées

#### 4.2.1 Tableau de bord

Le tableau de bord synthétise les équipements, ordres ouverts, interventions terminées, niveaux de stock, coûts, MTBF, MTTR, disponibilité et répartition des maintenances. Une connexion WebSocket peut afficher la télémétrie mise à jour.

#### 4.2.2 Carte d’usine

La carte 2D positionne les machines et représente leur statut par couleur. Les positions sont modifiables et conservées. La sélection d’un équipement ouvre sa fiche et facilite le diagnostic visuel d’une zone.

#### 4.2.3 Calendrier et planification

Le calendrier présente une semaine de travail et permet de déplacer les interventions. Les plans annuels associent des semaines, des machines et des checklists. Le backend matérialise les interventions arrivées à échéance.

#### 4.2.4 Équipements

La fiche équipement regroupe identification, fabricant, modèle, série, dates, fournisseur, localisation, description, photos, documents, pièces compatibles, historique et QR Code. Des imports Excel facilitent l’initialisation d’un parc important.

#### 4.2.5 Maintenance

L’écran maintenance propose les vues carte et liste, le filtrage, l’affectation, la checklist, les mesures, les commentaires, les pièces, la signature et la clôture. Une déclaration corrective peut être créée directement depuis la fiche machine.

#### 4.2.6 Stocks et fournisseurs

Le module inventaire suit quantités, seuils et emplacements. Lorsqu’un seuil minimal est franchi, une alerte est créée et le processus d’achat peut être déclenché. Les fournisseurs disposent d’un historique et d’indicateurs d’achat.

#### 4.2.7 Rapports et audit

Le système exporte des listes et analyses au format CSV, Excel et PDF. Les rapports d’intervention reprennent l’équipement, les dates, la priorité, la checklist, les observations et la signature. Le journal d’audit conserve les actions importantes.

#### 4.2.8 Application mobile

Le mobile permet l’authentification, la consultation des travaux, le scan QR, la saisie terrain et la signature tactile. L’identité EMDS World et la langue anglaise sont alignées avec le web.

### 4.3 Rebranding EMDS World

Le projet initial portait le nom GMAO Connect. La nouvelle identité EMDS World a été appliquée au web, au mobile, aux métadonnées PWA, à l’API, aux rapports et aux outils Windows. Le logo fourni a été converti en PNG transparent et adapté aux écrans. Les identifiants techniques historiques ont été conservés lorsqu’un changement risquait de casser les installations ou les données.

### 4.4 Optimisation et accessibilité

Les principaux écrans React sont chargés à la demande. Le bundle initial est passé d’environ 468 Ko à 315 Ko, les modules métier étant produits séparément. Un état de chargement accessible a été ajouté. Les boutons importants possèdent des libellés ARIA et les utilisateurs demandant moins d’animations bénéficient d’un mode réduit.

### 4.5 Sécurité et préparation à la production

La configuration de production impose une clé secrète explicite. L’endpoint `/api/health` vérifie également l’accès à la base. Docker attend que PostgreSQL et l’API soient sains. Les origines CORS, la base, la synchronisation, SMTP et Sentry sont configurables par environnement.

### 4.6 Validation et tests

| Test | Méthode | Résultat |
|---|---|---|
| Qualité frontend | `npm run lint` | Réussi sans avertissement. |
| Build frontend | TypeScript + Vite | Réussi, 64 modules transformés. |
| Tests backend | Pytest | 2 tests réussis. |
| Santé API | Requête `/api/health` | API et base opérationnelles. |
| Configuration mobile | `expo config --type public` | Configuration valide. |
| Docker | `docker compose config` | Configuration valide. |
| Package Windows | Script app-mode | Raccourci EMDS World généré. |

GitHub Actions répète automatiquement les tests backend, le lint/build frontend et la validation Expo lors des pushes et pull requests.

### 4.7 Résultats obtenus

Le système couvre le cycle complet : enregistrement d’un équipement, planification, affectation, exécution mobile, consommation de pièces, signature, rapport et analyse. Les données importées comprennent des dizaines d’équipements, des plans de checklist, des affectations hebdomadaires et des ordres préventifs générés. Le produit peut être exécuté localement, avec Docker ou sous forme d’application Windows.

### 4.8 Difficultés rencontrées

- Préserver les données tout en renommant le produit.
- Maintenir la compatibilité entre SQLite et PostgreSQL.
- Fournir une expérience cohérente sur écran large et téléphone.
- Gérer les statuts métier historiques en français tout en affichant une interface anglaise.
- Combiner fonctionnement local et réplication cloud sans rendre le cloud obligatoire.
- Produire des rapports, signatures et fichiers depuis plusieurs plateformes.
- Maintenir la sécurité sans compliquer les profils de démonstration.

Les solutions ont consisté à séparer identité visible et identifiants techniques, centraliser les traductions d’affichage, isoler les services cloud, ajouter des contrôles de configuration et automatiser les validations.

### 4.9 Limites

- La couverture de tests doit être étendue à l’ensemble des routes et workflows.
- L’ancien mécanisme FastAPI `on_event` doit migrer vers les lifespan handlers.
- Expo SDK et React Native doivent être mis à niveau.
- L’OCR et la maintenance prédictive avancée restent simulés ou optionnels.
- Les e-mails réels exigent une configuration SMTP.
- Les migrations doivent être entièrement gérées par Alembic.
- La synchronisation multi-site nécessite une politique de résolution des conflits.

### Conclusion du chapitre

La réalisation confirme la faisabilité d’une GMAO multi-plateforme, locale et évolutive. Les tests valident les principales chaînes de build et de santé. Les limites concernent surtout l’industrialisation à grande échelle et les intégrations externes.

## Conclusion générale et perspectives

EMDS World transforme un suivi de maintenance fragmenté en un système central, sécurisé et traçable. La solution relie les équipements, les interventions, les techniciens, les pièces, les fournisseurs et les indicateurs. L’architecture permet un démarrage simple avec SQLite, un déploiement centralisé avec PostgreSQL et une synchronisation cloud optionnelle.

Les apports principaux sont la couverture fonctionnelle, la mobilité, la traçabilité, le reporting, le fonctionnement local et l’ouverture vers l’IoT. Le rebranding, l’anglais unique, le chargement différé, les health checks et l’intégration continue renforcent la cohérence et la préparation à la production.

Les perspectives prioritaires sont l’augmentation des tests, l’adoption complète d’Alembic, la mise à niveau mobile, la supervision, les sauvegardes automatisées et la synchronisation offline robuste. À moyen terme, le système pourra intégrer le multi-site, les approbations, un portail fournisseur, le NFC et les notifications externes. À long terme, l’exploitation de capteurs réels, la prévision de panne, le diagnostic assisté et un assistant documentaire peuvent faire évoluer EMDS World vers une plateforme de maintenance intelligente.

## Bibliographie

1. FastAPI, *Documentation officielle*, https://fastapi.tiangolo.com/.
2. SQLAlchemy, *Unified Tutorial*, https://docs.sqlalchemy.org/.
3. React, *Documentation officielle*, https://react.dev/.
4. Vite, *Guide officiel*, https://vite.dev/.
5. Expo, *Documentation*, https://docs.expo.dev/.
6. PostgreSQL Global Development Group, *PostgreSQL Documentation*.
7. Docker, *Docker Compose Documentation*.
8. ISO 55000, *Asset management — Overview, principles and terminology*.
9. EN 13306, *Maintenance terminology*.
10. Documentation technique interne du projet EMDS World : architecture, schéma de base, spécifications et manuel utilisateur.
