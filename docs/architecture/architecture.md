# Technical Architecture Documentation - EMDS World

Ce document décrit l'architecture logicielle de l'application de Gestion de Maintenance Assistée par Ordinateur (GMAO).

---

## 1. Vue d'Ensemble de l'Architecture

L'application suit le modèle classique **Client-Serveur** découplé, conçu pour la scalabilité et la modularité.

```text
+------------------------+             HTTP / REST             +------------------------+
|      FRONTEND          | <=================================> |       BACKEND          |
|  React / TypeScript    |            (JSON / JWT)             |  FastAPI (Clean Arch)  |
|  Vanilla CSS Style     |                                     |  SQLite / PostgreSQL   |
+------------------------+                                     +------------------------+
```

### 1.1 Frontend (Le Client)
- **Vite & React (TypeScript)** : Fournit un environnement de build ultra-rapide et un typage statique robuste.
- **Routage par État** : L'interface utilise un routeur d'état React (`useState`) pour piloter la navigation, garantissant une synchronisation instantanée du sélecteur de rôle de test (RBAC) sans rechargement de page.
- **Vanilla CSS & HSL** : L'ensemble du design system utilise des variables CSS natifs organisés sous forme de tokens (thèmes, espacements, arrondis), avec effets de flou (backdrop-filter) et des transitions matérielles.
- **Dual-Mode Sync** : Le client API (`src/services/api.ts`) tente de joindre le serveur. S'il n'est pas disponible (mode hors-ligne ou absence de backend), il bascule automatiquement et de manière transparente sur une base de données locale simulée dans le `localStorage` du navigateur.

### 1.2 Backend (Le Serveur)
- **FastAPI (Python)** : Framework haute performance avec validation automatique via Pydantic et documentation Swagger interactive.
- **Couche d'Accès aux Données (ORM)** : SQLAlchemy abstrait la base de données SQLite/PostgreSQL.
- **Clean Architecture** : Le code est segmenté en couches étanches :
  - **`models/`** : Déclarations de schémas de base de données bruts.
  - **`schemas/`** : Modèles Pydantic pour la sérialisation, le filtrage et la validation des requêtes HTTP.
  - **`crud/`** : Logique métier pure (calculs de stocks, écriture automatique dans le journal d'audit, alertes).
  - **`routers/`** : Contrôleurs HTTP exposant les endpoints de l'API.

---

## 2. Structure Détaillée du Code Source

```text
emds-world/
│
├── backend/
│   ├── app/
│   │   ├── core/
│   │   │   ├── database.py       # Initialisation SQLAlchemy Engine/Session
│   │   │   └── auth.py           # Services JWT, bcrypt, dépendances RBAC
│   │   ├── models/
│   │   │   └── models.py         # Modèles SQL relationnels
│   │   ├── schemas/
│   │   │   └── schemas.py        # Schémas de validation Pydantic
│   │   ├── crud/
│   │   │   └── crud.py           # Fonctions de requête BD & Journalisation
│   │   ├── routers/              # Routeurs d'API découpés par domaine
│   │   │   ├── auth.py
│   │   │   ├── equipments.py
│   │   │   ├── work_orders.py
│   │   │   ├── parts.py
│   │   │   ├── suppliers.py
│   │   │   ├── dashboard.py
│   │   │   └── admin.py
│   │   └── main.py               # Serveur principal & Seeding automatique
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/           # Composants graphiques modulaires
│   │   │   ├── Icons.tsx         # Bibliothèque d'icônes SVG intégrés
│   │   │   ├── Dashboard.tsx     # KPIs & Graphes SVG (TRS, Coûts)
│   │   │   ├── FactoryMap.tsx    # Plan interactif de l'usine (2D)
│   │   │   ├── Calendar.tsx      # Calendrier hebdomadaire Drag & Drop
│   │   │   ├── Equipment.tsx     # Liste, Edition, scans OCR & QR
│   │   │   ├── Maintenance.tsx   # Checklists, Canvas Signature, Clôture
│   │   │   ├── Inventory.tsx     # Stocks de pièces et Bons d'achats
│   │   │   ├── Suppliers.tsx     # Base de données Fournisseurs
│   │   │   ├── AuditLogs.tsx     # Journal d'audit Admin
│   │   │   └── IoTSimulator.tsx  # Panneau IoT & Alarme de panne
│   │   ├── services/
│   │   │   └── api.ts            # Client API intelligent (Dual-mode HTTP/Mock)
│   │   ├── styles/
│   │   │   └── index.css         # Design system Vanilla CSS principal
│   │   ├── App.tsx               # Point de montage de l'interface & RBAC
│   │   └── main.tsx              # Index de montage React
│   ├── Dockerfile
│   ├── nginx.conf                # Nginx proxy pour le conteneur frontend
│   └── package.json
│
└── docker-compose.yml
```

---

## 3. Sécurité & Contrôle d'Accès (RBAC)

L'authentification s'appuie sur le standard **OAuth2 Password Flow** avec jetons **JWT**.
Chaque requête HTTP vers une route sécurisée transmet le token dans l'en-tête `Authorization: Bearer <token>`.

### Rôles supportés
1. **Admin** : Accès complet, y compris la consultation du Journal d'Audit et la modification des profils.
2. **Responsable Maintenance** : Création/modification des équipements, planification des ordres de travail, affectation des techniciens, et validation des réceptions de pièces.
3. **Technicien** : Consultation des ordres de travail qui lui sont assignés, exécution des checklists de terrain, signature numérique et clôture des rapports.
