"""EMDS World - Multi-Tenant Database Resolver
==============================================
Enables dynamic routing to isolated tenant databases based on:
  - Header: `X-Tenant-Slug` or `X-Tenant-ID`
  - Query parameter: `?tenant=<slug>`
  - Subdomain: `<slug>.yourdomain.com`
Falls back cleanly to the default single-tenant database (`gmao.db`).
Author: BS-MONS
"""

import os
from pathlib import Path
from typing import Dict, Generator, Optional
from fastapi import Request, HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from .database import SessionLocal as DefaultSessionLocal, engine as default_engine

PROJECT_ROOT = Path(__file__).resolve().parents[3]
CREATOR_TENANTS_DIR = PROJECT_ROOT / "creator" / "tenants"
DATA_TENANTS_DIR = PROJECT_ROOT / "data" / "tenants"

# Engine cache to prevent creating new connection pools on every request
_TENANT_ENGINES: Dict[str, any] = {}
_TENANT_SESSION_MAKERS: Dict[str, sessionmaker] = {}


def resolve_tenant_db_path(tenant_slug: str) -> Optional[Path]:
    """Finds the SQLite database file for a given tenant slug."""
    clean_slug = tenant_slug.strip().lower()

    # 1. Check creator/tenants/{slug}/gmao.db
    p1 = CREATOR_TENANTS_DIR / clean_slug / "gmao.db"
    if p1.exists():
        return p1

    # 2. Check data/tenants/{slug}/gmao.db
    p2 = DATA_TENANTS_DIR / clean_slug / "gmao.db"
    if p2.exists():
        return p2

    return None


def get_tenant_session_maker(tenant_slug: str) -> sessionmaker:
    """Gets or initializes a cached sessionmaker for a specific tenant database."""
    clean_slug = tenant_slug.strip().lower()

    if clean_slug in _TENANT_SESSION_MAKERS:
        return _TENANT_SESSION_MAKERS[clean_slug]

    db_path = resolve_tenant_db_path(clean_slug)
    if not db_path:
        raise HTTPException(
            status_code=404,
            detail=f"GMAO tenant '{clean_slug}' does not exist or database is missing."
        )

    db_url = f"sqlite:///{db_path.resolve().as_posix()}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    _TENANT_ENGINES[clean_slug] = engine
    _TENANT_SESSION_MAKERS[clean_slug] = session_factory
    return session_factory


def extract_tenant_slug(request: Request) -> Optional[str]:
    """Extracts tenant identifier from headers, query params, or subdomain."""
    # 1. Check Headers (recommended for API / Single Page App)
    tenant_header = request.headers.get("X-Tenant-Slug") or request.headers.get("X-Tenant-ID")
    if tenant_header:
        return tenant_header.strip()

    # 2. Check Query Parameters (e.g. ?tenant=acme)
    tenant_query = request.query_params.get("tenant")
    if tenant_query:
        return tenant_query.strip()

    # 3. Check Subdomain (e.g. acme.gmao.domain.com)
    host = request.headers.get("host", "").split(":")[0]
    parts = host.split(".")
    if len(parts) >= 3 and parts[0] not in ("www", "api", "app", "localhost"):
        return parts[0].strip()

    return None


def get_tenant_db(request: Request) -> Generator[Session, None, None]:
    """
    FastAPI dependency: dynamically yields a database session for the tenant,
    or falls back to the default database if no tenant is requested.
    """
    tenant_slug = extract_tenant_slug(request)

    if tenant_slug:
        session_factory = get_tenant_session_maker(tenant_slug)
        db = session_factory()
    else:
        db = DefaultSessionLocal()

    try:
        yield db
    finally:
        db.close()

