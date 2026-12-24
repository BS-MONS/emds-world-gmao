# EMDS World

EMDS World is a computerized maintenance management system (CMMS/GMAO) for
equipment, work orders, preventive maintenance, spare-parts inventory,
suppliers, telemetry, reporting, and mobile field operations.

## Project map

| Path | Purpose |
| --- | --- |
| `backend/` | FastAPI API, business logic, SQLAlchemy models, migrations, tests |
| `frontend/` | React and TypeScript web application |
| `desktop-app-mode/` | Packaged desktop web assets and Windows launchers |
| `desktop-release/` | Built Windows executable |
| `docs/` | Architecture, database, user guides, and project reports |
| `tools/` | Build, launch, import, and report-generation utilities |

For the complete layout and rules about where files belong, see
[PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md).

## Run locally

### Docker

1. Copy `.env.sample` to `.env` and configure the required values.
2. Start the stack:

   ```bash
   docker compose up --build
   ```

The frontend is available at `http://localhost` and the API documentation at
`http://localhost:8000/docs`.

### Manual development

Backend:

```bash
cd backend
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

## Validation

```bash
cd backend
python -m pytest tests -q

cd ../frontend
npm run lint
npm run build
```

## Documentation

Start with the [documentation index](docs/README.md). Important references
include the architecture overview, API specification, database schema, user
manual, Supabase setup, and development reports.

## Test accounts

Local seed data provides `admin`, `manager`, `tech1`, and `tech2`. Development
passwords and role details are documented in the user manual. Do not use seed
credentials in production.

## Author

Created and maintained by **BS-MONS**.
