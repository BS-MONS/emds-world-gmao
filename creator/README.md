# EMDS World - GMAO Factory & Multi-Tenant Creator

This subsystem allows you to generate and provision brand new Computerized Maintenance Management System (GMAO/CMMS) instances for client companies from a single dashboard.

---

## What It Does

When you enter a client company's details (Name, Industry, Contact, Admin Email, Password):

1. **Option 1: SaaS Isolated Database Mode**
   - Provisions an isolated SQLite database file (`creator/tenants/{slug}/gmao.db`).
   - Builds all 24 GMAO tables (`equipments`, `work_orders`, `users`, `roles`, `inventory`, `telemetry`, etc.).
   - Seeds standard roles and the client's own Administrator account.
   - Saves company profile and industry-specific defaults.
   - Dynamic routing through `backend/app/core/multitenant.py` allows your main backend to switch databases seamlessly using headers (`X-Tenant-Slug: acme`) or query parameters (`?tenant=acme`).

2. **Option 2: Standalone / Docker Instance Mode**
   - Creates a dedicated self-contained folder (`creator/instances/{slug}/`).
   - Assigns dedicated frontend/backend ports (e.g., 3001 and 8001).
   - Generates customized `.env`, `docker-compose.yml`, and `start_instance.bat`.
   - Provisions and pre-seeds an isolated `gmao.db` inside that directory.
   - Can be launched directly with Docker or exported to a client's private server.

---

## Quick Start: Launch the Creator Dashboard

Double-click `run_creator.bat` or run:

```bash
# Activate Python environment
.\.venv\Scripts\activate

# Start the Creator Dashboard on port 8080
python -m uvicorn creator.creator_app:app --host 0.0.0.0 --port 8080 --reload
```

Then visit in your browser:
👉 **[http://localhost:8080](http://localhost:8080)**

---

## File Structure

| Path | Purpose |
| --- | --- |
| `creator/engine.py` | Core provisioning engine implementing both SaaS and Standalone instance generation |
| `creator/creator_app.py` | FastAPI application serving the Creator Dashboard and REST API |
| `creator/templates/dashboard.html` | High-finish web UI for managing and generating GMAO clients |
| `creator/tenants/` | Stores isolated database files for SaaS tenants |
| `creator/instances/` | Stores standalone directories for Docker/self-hosted instances |
| `creator/tenants_registry.json` | Master tracking registry of all provisioned companies |
| `creator/run_creator.bat` | One-click Windows batch launcher |
| `creator/run_creator.ps1` | PowerShell launcher |
| `backend/app/core/multitenant.py` | Request resolver that binds FastAPI to tenant databases dynamically |

---

## API Endpoints

- `GET /` — Interactive Creator Web Dashboard
- `GET /api/tenants` — Returns all created companies and their database status
- `POST /api/tenants/create` — Provisions a new GMAO instance (SaaS or Standalone)
- `GET /api/tenants/{slug}/db` — Downloads the tenant's SQLite database file
- `DELETE /api/tenants/{slug}` — Removes tenant from registry and cleans up files
- `GET /api/stats` — Summary KPIs (total instances, disk space used)

---

**Author:** BS-MONS

