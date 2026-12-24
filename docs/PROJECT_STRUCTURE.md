# Project structure

This document is the placement guide for the EMDS World repository.

```text
emds world/
|-- backend/                 FastAPI service
|   |-- alembic/             Database migrations
|   |-- app/
|   |   |-- core/            Shared infrastructure and domain services
|   |   |-- crud/            Database operations
|   |   |-- models/          SQLAlchemy models
|   |   |-- routers/         HTTP API endpoints
|   |   `-- schemas/         Pydantic request/response models
|   |-- scripts/             Data import and seed utilities
|   |-- tests/               Backend automated tests
|   `-- uploads/             Runtime-uploaded files
|-- frontend/                React web client
|   |-- public/              Static public assets
|   `-- src/                 TypeScript application source
|-- desktop-app-mode/        Generated desktop-mode bundles and shortcuts
|-- desktop-release/         Distributable Windows builds
|-- docs/
|   |-- architecture/        Architecture, API, ERD, feature coverage
|   |-- database/            Schema and synchronization setup
|   |-- guides/              User and operator documentation
|   `-- reports/             Source reports, PDFs, extracted requirements
|-- tools/                   Repository-wide build and reporting scripts
|-- docker-compose.yml       Production-like local stack
`-- README.md                Main project entry point
```

## Placement rules

- Put backend endpoints in `backend/app/routers/` and reusable processing in
  `backend/app/core/`.
- Put React pages/components under `frontend/src/`; never edit `frontend/dist/`
  directly because it is generated.
- Put new documentation in the matching `docs/` category.
- Put repository-wide automation in `tools/`; backend-only data utilities stay
  in `backend/scripts/`.
- Do not commit `.env`, dependency folders, caches, logs, or rebuildable output.
- Treat `backend/gmao.db`, `backend/uploads/`, and release artifacts as runtime
  data. Move or delete them only as part of an explicit migration or cleanup.
