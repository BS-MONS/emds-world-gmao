from datetime import datetime
from pathlib import Path
import os
import shutil
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.auth import admin_only, admin_or_manager
from ..core.database import get_db
from ..core.email import send_email, smtp_configured
from ..core.security import revoke_session, security_status
from ..crud import crud
from ..models import models
from ..schemas import schemas


router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/audit-logs", response_model=List[schemas.AuditLog])
def read_audit_logs(
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_only),
):
    return crud.get_audit_logs(db, limit=limit)


@router.get("/users", response_model=List[schemas.User])
def read_users(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    return crud.get_users(db)


@router.get("/roles", response_model=List[schemas.Role])
def read_roles(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    return crud.get_roles(db)


@router.patch("/users/{user_id}", response_model=schemas.User)
def update_user(
    user_id: int,
    updates: schemas.UserUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_only),
):
    if updates.email:
        existing = crud.get_user_by_email(db, email=updates.email)
        if existing and existing.id != user_id:
            raise HTTPException(status_code=400, detail="Cette adresse e-mail est deja utilisee par un autre compte")
    db_user = crud.update_user(db, user_id, updates)
    if not db_user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    crud.create_audit_log(db, current_user.id, f"Modification du compte utilisateur {db_user.username}", "User", db_user.id)
    return db_user


@router.get("/security/status")
def read_security_status(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_only),
):
    return security_status(db)


@router.post("/security/sessions/revoke")
def revoke_user_session(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_only),
):
    revoke_session(db, session_id)
    crud.create_audit_log(db, current_user.id, f"Revocation de session utilisateur {session_id}", "Session", None)
    return {"success": True, "session_id": session_id}


@router.post("/email/test")
def send_test_email(
    to_address: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_only),
):
    result = send_email(
        to_address,
        "Test notification GMAO",
        "Les notifications e-mail GMAO sont operationnelles.",
    )
    crud.create_audit_log(db, current_user.id, f"Test e-mail vers {to_address}", "Email", None)
    return {"smtp_configured": smtp_configured(), **result}


@router.post("/backups/sqlite")
def create_sqlite_backup(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_only),
):
    database_url = os.getenv("DATABASE_URL", "sqlite:///./gmao.db")
    if not database_url.startswith("sqlite:///"):
        return {
            "success": False,
            "message": "La base active n'est pas SQLite. Utiliser pg_dump ou la strategie PostgreSQL de l'infrastructure.",
            "database_url": database_url.split("@")[-1],
        }

    db_path = Path(database_url.replace("sqlite:///", ""))
    if not db_path.is_absolute():
        db_path = (Path.cwd() / db_path).resolve()
    if not db_path.exists():
        raise HTTPException(status_code=404, detail="Fichier SQLite introuvable")

    backup_dir = db_path.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup_path = backup_dir / f"{db_path.stem}-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}.db"
    shutil.copy2(db_path, backup_path)
    crud.create_audit_log(db, current_user.id, f"Sauvegarde SQLite creee: {backup_path.name}", "Backup", None)
    return {"success": True, "backup_path": str(backup_path)}
