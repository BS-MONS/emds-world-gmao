from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..core.database import get_db
from ..core.auth import get_current_user
from ..schemas import schemas
from ..crud import crud
from ..models import models

router = APIRouter(prefix="/notifications", tags=["notifications"])

@router.get("/", response_model=List[schemas.Notification])
def read_notifications(
    unread_only: bool = False,
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return crud.get_notifications(db, unread_only=unread_only, skip=skip, limit=limit)

@router.put("/{note_id}/read", response_model=schemas.Notification)
def mark_read(
    note_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    note = crud.mark_notification_read(db, note_id)
    if not note:
        raise HTTPException(status_code=404, detail="Notification non trouvée")
    return note

@router.post("/mark-all-read")
def mark_all_read(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    count = db.query(models.Notification).filter(models.Notification.is_read == False).update(
        {"is_read": True}, synchronize_session=False
    )
    db.commit()
    return {"success": True, "count": count}
