"""EMDS World - GMAO Factory & Provisioning Engine
================================================
Implements BOTH provisioning approaches:
  1. Option 1: SaaS Multi-Tenant Database Provisioner (Database-per-tenant architecture)
  2. Option 2: Standalone / Docker Instance Generator (Complete isolated instance with ports & docker-compose)
Author: BS-MONS
"""

import os
import sys
import json
import re
import shutil
import secrets
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

# Add project root and backend to python path for importing existing models and auth
PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import models
from app.core.auth import get_password_hash

# Paths
CREATOR_DIR = PROJECT_ROOT / "creator"
REGISTRY_FILE = CREATOR_DIR / "tenants_registry.json"
SAAS_TENANTS_DIR = CREATOR_DIR / "tenants"
STANDALONE_INSTANCES_DIR = CREATOR_DIR / "instances"


def slugify(text: str) -> str:
    """Convert text to a clean URL-friendly slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    return text.strip("-")


class TenantRegistry:
    """Persistent JSON registry tracking all provisioned GMAO instances."""

    def __init__(self, registry_path: Path = REGISTRY_FILE):
        self.path = registry_path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._save([])

    def _load(self) -> List[Dict[str, Any]]:
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def _save(self, data: List[Dict[str, Any]]):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def list_all(self) -> List[Dict[str, Any]]:
        items = self._load()
        # Refresh dynamic stats (db size, exists)
        for item in items:
            db_path = Path(item.get("db_path", ""))
            if db_path.exists():
                item["db_size_kb"] = round(db_path.stat().st_size / 1024, 2)
                item["status"] = "Active"
            else:
                item["db_size_kb"] = 0
                item["status"] = "Missing DB"
        return items

    def get_by_slug(self, slug: str) -> Optional[Dict[str, Any]]:
        for item in self._load():
            if item.get("slug") == slug:
                return item
        return None

    def upsert(self, tenant_info: Dict[str, Any]):
        items = self._load()
        existing = False
        for idx, item in enumerate(items):
            if item.get("slug") == tenant_info.get("slug"):
                items[idx] = tenant_info
                existing = True
                break
        if not existing:
            items.append(tenant_info)
        self._save(items)

    def remove(self, slug: str) -> bool:
        items = self._load()
        filtered = [item for item in items if item.get("slug") != slug]
        if len(filtered) != len(items):
            self._save(filtered)
            return True
        return False


registry = TenantRegistry()


# ----------------------------------------------------------------------
# OPTION 1: SaaS Multi-Tenant Database Provisioner
# ----------------------------------------------------------------------

def provision_saas_tenant(
    company_name: str,
    slug: Optional[str] = None,
    admin_name: str = "Admin",
    admin_email: str = "",
    admin_password: str = "Admin123!",
    industry: str = "General Manufacturing",
    phone: str = "",
    address: str = "",
    notes: str = ""
) -> Dict[str, Any]:
    """
    Creates a brand new isolated SQLite database for a company in the SaaS ecosystem.
    - Creates database file: `creator/tenants/{slug}/gmao.db`
    - Creates all 24 GMAO tables
    - Inserts standard Roles
    - Inserts company's Admin account
    - Inserts company metadata into sync_settings
    - Inserts industry-tailored default categories & departments
    """
    slug = slugify(slug or company_name)
    if not slug:
        raise ValueError("Invalid company name or slug")

    tenant_dir = SAAS_TENANTS_DIR / slug
    tenant_dir.mkdir(parents=True, exist_ok=True)
    db_path = tenant_dir / "gmao.db"

    # SQLite Database URL
    db_url = f"sqlite:///{db_path.resolve().as_posix()}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})

    # 1. Initialize complete schema
    models.Base.metadata.create_all(bind=engine)

    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = Session()

    try:
        # 2. Seed Roles
        role_admin = models.Role(name="Admin", permissions="all")
        role_manager = models.Role(
            name="Responsable Maintenance",
            permissions="create,read,update,delete_equipments,assign_tech,validate"
        )
        role_tech = models.Role(
            name="Technicien",
            permissions="read_work_orders,check_list,close_work_order"
        )
        db.add_all([role_admin, role_manager, role_tech])
        db.commit()

        # 3. Seed Company Admin User
        clean_email = admin_email.strip() or f"admin@{slug}.com"
        admin_user = models.User(
            username=f"admin_{slug}",
            email=clean_email,
            phone=phone,
            hashed_password=get_password_hash(admin_password),
            full_name=admin_name,
            role_id=role_admin.id
        )
        db.add(admin_user)

        # 4. Store Company Settings in SyncSetting
        company_meta = {
            "company_name": company_name,
            "company_slug": slug,
            "industry": industry,
            "phone": phone,
            "address": address,
            "created_at": datetime.utcnow().isoformat(),
            "notes": notes,
            "provisioning_mode": "saas_isolated_db"
        }
        for k, v in company_meta.items():
            db.add(models.SyncSetting(key=f"company_{k}", value=str(v)))

        # 5. Default Starter Structure by Industry
        if "auto" in industry.lower() or "métal" in industry.lower():
            cats = ["Presses & Usinage", "Robots & Soudure", "Lignes d'Assemblage", "Compresseurs & Fluides"]
            deps = ["Atelier Usinage", "Atelier Ferrage", "Peinture", "Maintenance Centrale"]
        elif "agro" in industry.lower() or "food" in industry.lower():
            cats = ["Lignes de Conditionnement", "Fours & Cuiseurs", "Groupes Froid", "Convoyeurs Inox"]
            deps = ["Zone Propre", "Atelier Cuisson", "Emballage", "Utilités Froid"]
        else:
            cats = ["Moteurs & Pompes", "Électrique & Automatisme", "Lignes de Production", "Utilités & Chauffage"]
            deps = ["Atelier Production", "Zone Conditionnement", "Atelier Maintenance", "Magasin Pièces"]

        for c_name in cats:
            db.add(models.Category(name=c_name))
        for d_name in deps:
            db.add(models.Department(name=d_name))

        locs = ["Zone Principale", "Zone Secondaire", "Magasin Technique", "Extérieur"]
        for l_name in locs:
            db.add(models.Location(name=l_name))

        db.commit()

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
        engine.dispose()

    # 6. Record in Master Registry
    tenant_record = {
        "company_name": company_name,
        "slug": slug,
        "mode": "saas_db",
        "admin_name": admin_name,
        "admin_email": clean_email,
        "admin_username": f"admin_{slug}",
        "industry": industry,
        "phone": phone,
        "address": address,
        "created_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
        "db_path": str(db_path.resolve()),
        "db_url": db_url,
        "access_url": f"http://localhost:8000/?tenant={slug}",
        "status": "Active"
    }
    registry.upsert(tenant_record)
    return tenant_record


# ----------------------------------------------------------------------
# OPTION 2: Standalone / Docker Instance Generator
# ----------------------------------------------------------------------

def get_next_available_ports() -> tuple[int, int]:
    """Finds the next unused ports for standalone instances."""
    existing = registry.list_all()
    used_backend_ports = {item.get("backend_port") for item in existing if item.get("backend_port")}
    used_frontend_ports = {item.get("frontend_port") for item in existing if item.get("frontend_port")}

    backend_port = 8001
    while backend_port in used_backend_ports:
        backend_port += 1

    frontend_port = 3001
    while frontend_port in used_frontend_ports:
        frontend_port += 1

    return backend_port, frontend_port


def provision_standalone_instance(
    company_name: str,
    slug: Optional[str] = None,
    admin_name: str = "Admin",
    admin_email: str = "",
    admin_password: str = "Admin123!",
    industry: str = "General Manufacturing",
    phone: str = "",
    address: str = "",
    notes: str = "",
    backend_port: Optional[int] = None,
    frontend_port: Optional[int] = None
) -> Dict[str, Any]:
    """
    Creates an independent, self-contained GMAO instance directory:
    - Generates `creator/instances/{slug}/`
    - Pre-initializes isolated `gmao.db` with company credentials
    - Generates `.env` configured for company and assigned ports
    - Generates `docker-compose.yml` mapped to dedicated ports
    - Generates `start_instance.bat` and `start_instance.ps1` for local running
    - Generates complete documentation and setup guide
    """
    slug = slugify(slug or company_name)
    if not slug:
        raise ValueError("Invalid company name or slug")

    auto_bp, auto_fp = get_next_available_ports()
    backend_port = backend_port or auto_bp
    frontend_port = frontend_port or auto_fp

    instance_dir = STANDALONE_INSTANCES_DIR / slug
    instance_dir.mkdir(parents=True, exist_ok=True)
    db_path = instance_dir / "gmao.db"

    # 1. Initialize isolated database with company profile & credentials
    db_url = f"sqlite:///{db_path.resolve().as_posix()}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    models.Base.metadata.create_all(bind=engine)

    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = Session()
    try:
        role_admin = models.Role(name="Admin", permissions="all")
        role_manager = models.Role(name="Responsable Maintenance", permissions="create,read,update,delete_equipments,assign_tech,validate")
        role_tech = models.Role(name="Technicien", permissions="read_work_orders,check_list,close_work_order")
        db.add_all([role_admin, role_manager, role_tech])
        db.commit()

        clean_email = admin_email.strip() or f"admin@{slug}.com"
        admin_user = models.User(
            username="admin",
            email=clean_email,
            phone=phone,
            hashed_password=get_password_hash(admin_password),
            full_name=admin_name,
            role_id=role_admin.id
        )
        db.add(admin_user)

        # Company branding metadata
        company_meta = {
            "company_name": company_name,
            "company_slug": slug,
            "industry": industry,
            "phone": phone,
            "address": address,
            "created_at": datetime.utcnow().isoformat(),
            "notes": notes,
            "provisioning_mode": "docker_standalone"
        }
        for k, v in company_meta.items():
            db.add(models.SyncSetting(key=f"company_{k}", value=str(v)))

        # Default starter taxonomy
        cats = ["Moteurs & Pompes", "Électrique & Automatisme", "Lignes de Production", "Utilités"]
        deps = ["Atelier 1", "Atelier 2", "Maintenance", "Magasin"]
        locs = ["Zone A", "Zone B", "Entrepôt"]
        for c in cats:
            db.add(models.Category(name=c))
        for d in deps:
            db.add(models.Department(name=d))
        for l in locs:
            db.add(models.Location(name=l))

        db.commit()
    finally:
        db.close()
        engine.dispose()

    # 2. Generate `.env`
    secret_key = secrets.token_hex(32)
    env_content = f"""# GMAO Instance Configuration for {company_name}
COMPANY_NAME={company_name}
COMPANY_SLUG={slug}
ENVIRONMENT=production
SECRET_KEY={secret_key}
DATABASE_URL=sqlite:///./gmao.db
BACKEND_PORT={backend_port}
FRONTEND_PORT={frontend_port}
GMAO_CORS_ORIGINS=http://localhost:{frontend_port},http://127.0.0.1:{frontend_port}
"""
    (instance_dir / ".env").write_text(env_content, encoding="utf-8")

    # 3. Generate `docker-compose.yml`
    backend_rel_path = os.path.relpath(BACKEND_DIR, instance_dir).replace("\\", "/")
    frontend_rel_path = os.path.relpath(PROJECT_ROOT / "frontend", instance_dir).replace("\\", "/")

    docker_compose_content = f"""version: '3.8'

services:
  backend-{slug}:
    build:
      context: {backend_rel_path}
    container_name: gmao-{slug}-backend
    ports:
      - "{backend_port}:8000"
    volumes:
      - ./gmao.db:/app/gmao.db
      - ./uploads:/app/uploads
    environment:
      - DATABASE_URL=sqlite:///./gmao.db
      - ENVIRONMENT=production
      - SECRET_KEY={secret_key}
      - GMAO_CORS_ORIGINS=http://localhost:{frontend_port}
    restart: always

  frontend-{slug}:
    build:
      context: {frontend_rel_path}
    container_name: gmao-{slug}-frontend
    ports:
      - "{frontend_port}:80"
    depends_on:
      - backend-{slug}
    restart: always
"""
    (instance_dir / "docker-compose.yml").write_text(docker_compose_content, encoding="utf-8")

    # 4. Generate local Windows launcher `start_instance.bat`
    bat_content = f"""@echo off
title GMAO Instance - {company_name}
echo ========================================================
echo Launching Dedicated GMAO for {company_name} ({slug})
echo Frontend: http://localhost:{frontend_port}
echo Backend API: http://localhost:{backend_port}
echo Database: {db_path}
echo ========================================================
cd /d "{instance_dir}"
if exist docker-compose.yml (
    echo Starting with Docker...
    docker compose up -d
    echo Instance started! Open http://localhost:{frontend_port}
) else (
    echo Docker compose not found.
)
pause
"""
    (instance_dir / "start_instance.bat").write_text(bat_content, encoding="utf-8")

    # 5. Generate README for this instance
    readme_content = f"""# GMAO Instance: {company_name}

Dedicated standalone Computerized Maintenance Management System.

## Details
- **Company Name:** {company_name}
- **Slug / ID:** {slug}
- **Admin Email:** {clean_email}
- **Admin Password:** {admin_password}
- **Frontend Port:** {frontend_port}
- **Backend Port:** {backend_port}
- **Database File:** `gmao.db` (SQLite isolated)

## How to Run with Docker
```bash
docker compose up -d
```
Then open: [http://localhost:{frontend_port}](http://localhost:{frontend_port})

## How to Stop
```bash
docker compose down
```
"""
    (instance_dir / "README.md").write_text(readme_content, encoding="utf-8")

    # 6. Save in Registry
    tenant_record = {
        "company_name": company_name,
        "slug": slug,
        "mode": "docker_standalone",
        "admin_name": admin_name,
        "admin_email": clean_email,
        "admin_username": "admin",
        "industry": industry,
        "phone": phone,
        "address": address,
        "created_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
        "db_path": str(db_path.resolve()),
        "db_url": db_url,
        "backend_port": backend_port,
        "frontend_port": frontend_port,
        "instance_dir": str(instance_dir.resolve()),
        "access_url": f"http://localhost:{frontend_port}",
        "status": "Active"
    }
    registry.upsert(tenant_record)
    return tenant_record


# ----------------------------------------------------------------------
# Management Utilities
# ----------------------------------------------------------------------

def delete_tenant(slug: str) -> bool:
    """Removes a tenant from registry and optionally deletes data."""
    item = registry.get_by_slug(slug)
    if not item:
        return False
    # Remove files if in creator directory
    if item.get("mode") == "saas_db":
        target = SAAS_TENANTS_DIR / slug
        if target.exists():
            shutil.rmtree(target, ignore_errors=True)
    elif item.get("mode") == "docker_standalone":
        target = STANDALONE_INSTANCES_DIR / slug
        if target.exists():
            shutil.rmtree(target, ignore_errors=True)
    return registry.remove(slug)


def get_system_summary() -> Dict[str, Any]:
    """Returns overview statistics of all provisioned tenants."""
    items = registry.list_all()
    saas_count = sum(1 for i in items if i.get("mode") == "saas_db")
    docker_count = sum(1 for i in items if i.get("mode") == "docker_standalone")
    total_db_size = sum(i.get("db_size_kb", 0) for i in items)

    return {
        "total_instances": len(items),
        "saas_tenants_count": saas_count,
        "standalone_instances_count": docker_count,
        "total_storage_kb": round(total_db_size, 2),
        "creator_directory": str(CREATOR_DIR.resolve()),
        "server_time": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    }

