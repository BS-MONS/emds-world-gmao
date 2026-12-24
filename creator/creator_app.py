"""EMDS World - GMAO Factory Web Server & API
=============================================
Hosts the Super-Admin Creator Dashboard on port 8080.
Provides REST endpoints to provision, manage, and download GMAO instances.
Author: BS-MONS
"""

import os
import sys
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, EmailStr
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware

# Ensure imports work regardless of current directory
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(PROJECT_ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from creator.engine import (
    registry,
    provision_saas_tenant,
    provision_standalone_instance,
    delete_tenant as engine_delete_tenant,
    get_system_summary
)

app = FastAPI(
    title="EMDS World - GMAO Factory & Creator API",
    description="Multi-Tenant Provisioning and Instance Generation Engine",
    version="2.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

TEMPLATE_PATH = CURRENT_DIR / "templates" / "dashboard.html"


class CreateTenantRequest(BaseModel):
    company_name: str
    company_slug: Optional[str] = None
    industry: Optional[str] = "General Manufacturing"
    phone: Optional[str] = ""
    address: Optional[str] = ""
    admin_name: Optional[str] = "Admin"
    admin_email: str
    admin_password: str
    mode: str = "saas_db"  # "saas_db" or "docker_standalone"
    backend_port: Optional[int] = None
    frontend_port: Optional[int] = None
    notes: Optional[str] = ""


@app.get("/", response_class=HTMLResponse)
def get_creator_dashboard():
    """Serves the interactive Creator Web Dashboard."""
    if not TEMPLATE_PATH.exists():
        raise HTTPException(status_code=500, detail="Dashboard template missing")
    return HTMLResponse(content=TEMPLATE_PATH.read_text(encoding="utf-8"))


@app.get("/api/tenants")
def list_tenants():
    """Lists all provisioned company GMAO instances and their status."""
    return registry.list_all()


@app.get("/api/stats")
def get_stats():
    """Returns overview statistics of all instances and storage."""
    return get_system_summary()


@app.post("/api/tenants/create")
def create_tenant(req: CreateTenantRequest):
    """
    Provisions a brand new GMAO instance according to the selected mode:
      - Option 1 (saas_db): Dedicated SQLite database file with all GMAO tables.
      - Option 2 (docker_standalone): Complete isolated folder with docker-compose, .env, and DB.
    """
    try:
        if req.mode == "docker_standalone":
            result = provision_standalone_instance(
                company_name=req.company_name,
                slug=req.company_slug,
                admin_name=req.admin_name,
                admin_email=req.admin_email,
                admin_password=req.admin_password,
                industry=req.industry,
                phone=req.phone,
                address=req.address,
                notes=req.notes,
                backend_port=req.backend_port,
                frontend_port=req.frontend_port
            )
        else:
            result = provision_saas_tenant(
                company_name=req.company_name,
                slug=req.company_slug,
                admin_name=req.admin_name,
                admin_email=req.admin_email,
                admin_password=req.admin_password,
                industry=req.industry,
                phone=req.phone,
                address=req.address,
                notes=req.notes
            )
        return result
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/tenants/{slug}/db")
def download_tenant_database(slug: str):
    """Allows downloading the isolated SQLite database file directly."""
    tenant = registry.get_by_slug(slug)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    db_path = Path(tenant.get("db_path", ""))
    if not db_path.exists():
        raise HTTPException(status_code=404, detail="Database file not found on disk")
    return FileResponse(
        path=db_path,
        filename=f"{slug}_gmao.db",
        media_type="application/octet-stream"
    )


@app.delete("/api/tenants/{slug}")
def delete_tenant(slug: str):
    """Deletes tenant from registry and cleans up associated files."""
    success = engine_delete_tenant(slug)
    if not success:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return {"status": "success", "message": f"Tenant '{slug}' removed"}


if __name__ == "__main__":
    import uvicorn
    print("=================================================================")
    print("  EMDS World - GMAO Factory & Multi-Tenant Creator Dashboard     ")
    print("  Open in browser: http://localhost:8080                         ")
    print("=================================================================")
    uvicorn.run("creator.creator_app:app", host="0.0.0.0", port=8080, reload=True)

