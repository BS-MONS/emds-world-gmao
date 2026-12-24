from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload, selectinload

from ..core.database import get_db
from ..core.auth import get_current_user
from ..core import predictive_maintenance
from ..models import models

router = APIRouter(prefix="/predictive", tags=["predictive"])


def _risk_query_options():
    return (
        joinedload(models.Equipment.category),
        selectinload(models.Equipment.work_orders).selectinload(models.WorkOrder.checklist_items),
    )


@router.get("/equipment/{eq_id}")
def get_equipment_risk(eq_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    equipment = db.query(models.Equipment).options(*_risk_query_options()).filter(models.Equipment.id == eq_id).first()
    if not equipment:
        raise HTTPException(status_code=404, detail="Equipement introuvable")
    return predictive_maintenance.predict_for_equipment(db, equipment)


@router.get("/at-risk")
def get_at_risk_equipment(limit: int = 5, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    limit = max(1, min(limit, 20))
    return predictive_maintenance.rank_equipment_by_risk(db, limit=limit)


@router.get("/model-info")
def get_model_info(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return predictive_maintenance.get_model_info(db)
