from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Optional
import json
from datetime import datetime
from pathlib import Path
from ..core.database import get_db
from ..core.auth import get_current_user, admin_or_manager, technician_or_above
from ..core.uploads import save_upload
from ..schemas import schemas
from ..crud import crud
from ..models import models

router = APIRouter(prefix="/work-orders", tags=["work-orders"])

WORK_ORDER_UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads" / "work_orders"
WORK_ORDER_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ALLOWED_IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}

@router.get("/", response_model=List[schemas.WorkOrder])
def read_work_orders(
    tech_id: Optional[int] = None,
    equipment_id: Optional[int] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # Technicians only see their assigned work orders by default, unless they request another filter or are higher roles
    if current_user.role.name == "Technicien" and tech_id is None:
        tech_id = current_user.id

    return crud.get_work_orders(db, tech_id=tech_id, equipment_id=equipment_id, status=status, skip=skip, limit=limit)

@router.get("/{wo_id}", response_model=schemas.WorkOrder)
def read_work_order(
    wo_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    db_wo = crud.get_work_order_by_id(db, wo_id)
    if not db_wo:
        raise HTTPException(status_code=404, detail="Ordre de travail non trouvé")
    return db_wo

@router.post("/{wo_id}/initialize-checklist", response_model=schemas.WorkOrder)
def initialize_work_order_checklist(
    wo_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(technician_or_above),
):
    db_wo = crud.get_work_order_by_id(db, wo_id)
    if not db_wo:
        raise HTTPException(status_code=404, detail="Ordre de travail non trouve")
    if db_wo.checklist_items:
        return db_wo

    descriptions = []
    for plan in sorted(db_wo.equipment.maintenance_plans, key=lambda item: item.next_due or datetime.max):
        payload = {}
        if plan.checklist_template:
            try:
                payload = json.loads(plan.checklist_template)
            except (TypeError, json.JSONDecodeError):
                payload = {"items": [{"description": line} for line in plan.checklist_template.splitlines() if line.strip()]}
        for item in payload.get("items", []):
            value = item.get("description") if isinstance(item, dict) else str(item)
            if value and value not in descriptions:
                descriptions.append(value)
                db.add(models.ChecklistItem(
                    work_order_id=db_wo.id,
                    description=value,
                    checked=False,
                    type=item.get("type", "checkbox") if isinstance(item, dict) else "checkbox",
                    numeric_unit=item.get("numeric_unit") if isinstance(item, dict) else None,
                ))

    if not descriptions:
        defaults = [
            ("Securiser et consigner la machine", "checkbox"),
            ("Identifier et documenter la cause de la panne", "checkbox"),
            ("Effectuer la reparation ou la mise en securite", "checkbox"),
            ("Tester le redemarrage et valider le fonctionnement", "pass_fail"),
        ]
        for description, item_type in defaults:
            db.add(models.ChecklistItem(work_order_id=db_wo.id, description=description, checked=False, type=item_type))

    if current_user.role.name == "Technicien" and db_wo.assigned_tech_id is None:
        db_wo.assigned_tech_id = current_user.id
    db.commit()
    db.refresh(db_wo)
    return db_wo

@router.post("/", response_model=schemas.WorkOrder, status_code=status.HTTP_201_CREATED)
def create_new_work_order(
    wo: schemas.WorkOrderCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager)
):
    # If equipment is down, set equipment status to "En panne" or "En maintenance"
    db_eq = crud.get_equipment_by_id(db, wo.equipment_id)
    if not db_eq:
        raise HTTPException(status_code=400, detail="Équipement non trouvé")
        
    if wo.type == "Urgente" or wo.priority == "Critique":
        db_eq.status = "En panne"
    elif db_eq.status == "En marche":
        db_eq.status = "En maintenance"
        
    db.commit()
    
    return crud.create_work_order(db, wo, user_id=current_user.id)

@router.put("/{wo_id}", response_model=schemas.WorkOrder)
def update_existing_work_order(
    wo_id: int,
    wo: schemas.WorkOrderUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(technician_or_above)
):
    wo_data = wo.model_dump(exclude_unset=True)

    # Enforce constraints based on roles:
    # Technicians can update status, close work orders, add duration, but not change equipment, scheduled date, etc.
    if current_user.role.name == "Technicien":
        # Check if the technician is assigned to this work order
        db_wo = crud.get_work_order_by_id(db, wo_id)
        if not db_wo or db_wo.assigned_tech_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="Vous ne pouvez modifier que les ordres de travail qui vous sont assignés."
            )

        # Tech cannot reschedule or change priority/title, but can change status & actual_duration
        allowed_keys = ["status", "actual_duration", "closed_at"]
        for key in wo_data.keys():
            if key not in allowed_keys:
                raise HTTPException(
                    status_code=403,
                    detail=f"Les techniciens ne peuvent pas modifier le champ : {key}"
                )

    # Closing a work order always requires a complete checklist, regardless of caller
    # role — this mirrors the guard in the dedicated /close endpoint so there is a
    # single set of rules for marking a work order "Terminée".
    if wo_data.get("status") == "Terminée":
        db_wo = db_wo if current_user.role.name == "Technicien" else crud.get_work_order_by_id(db, wo_id)
        if not db_wo:
            raise HTTPException(status_code=404, detail="Ordre de travail non trouvé")
        if db_wo.status != "Terminée":
            incomplete_items = [item for item in db_wo.checklist_items if item.type != "signature" and not item.checked]
            if incomplete_items:
                raise HTTPException(
                    status_code=409,
                    detail=f"Checklist incomplete: {len(incomplete_items)} point(s) restent a valider",
                )

    updated = crud.update_work_order(db, wo_id, wo, user_id=current_user.id)
    if not updated:
        raise HTTPException(status_code=404, detail="Ordre de travail non trouvé")
    return updated

@router.put("/checklist-item/{item_id}", response_model=schemas.ChecklistItem)
def update_checklist(
    item_id: int,
    checked: bool,
    numeric_value: Optional[float] = None,
    pass_fail: Optional[str] = None,
    comment: Optional[str] = None,
    signature_data: Optional[str] = None,
    photo_url: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(technician_or_above)
):
    item = db.query(models.ChecklistItem).filter(models.ChecklistItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Élément de checklist non trouvé")
    if current_user.role.name == "Technicien" and item.work_order.assigned_tech_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Vous ne pouvez modifier que la checklist des ordres de travail qui vous sont assignés."
        )

    updated = crud.update_checklist_item(
        db,
        item_id=item_id,
        checked=checked,
        val=numeric_value,
        pf=pass_fail,
        comm=comment,
        sig=signature_data,
        p_url=photo_url
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Élément de checklist non trouvé")
    return updated

# Close work order with photo upload & technician signature
@router.post("/{wo_id}/close")
def close_work_order_with_assets(
    wo_id: int,
    actual_duration: float = Form(...),
    signature: str = Form(...), # Base64 string signature
    comment: Optional[str] = Form(None),
    technician_name: Optional[str] = Form(None),
    start_time: Optional[str] = Form(None),
    end_time: Optional[str] = Form(None),
    photo: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(technician_or_above)
):
    db_wo = crud.get_work_order_by_id(db, wo_id)
    if not db_wo:
        raise HTTPException(status_code=404, detail="Ordre de travail non trouvé")
        
    if current_user.role.name == "Technicien" and db_wo.assigned_tech_id != current_user.id:
        raise HTTPException(status_code=403, detail="Non autorisé")
        
    incomplete_items = [item for item in db_wo.checklist_items if item.type != "signature" and not item.checked]
    if incomplete_items:
        raise HTTPException(
            status_code=409,
            detail=f"Checklist incomplete: {len(incomplete_items)} point(s) restent a valider",
        )

    if start_time and end_time:
        try:
            started = datetime.fromisoformat(start_time)
            finished = datetime.fromisoformat(end_time)
        except ValueError:
            raise HTTPException(status_code=422, detail="Format de date ou heure invalide")
        if finished < started:
            raise HTTPException(status_code=422, detail="L'heure de fin doit etre posterieure a l'heure de debut")
        actual_duration = round((finished - started).total_seconds() / 3600, 2)

    db_wo.status = "Terminée"
    db_wo.actual_duration = actual_duration
    db_wo.closed_at = datetime.utcnow()
    
    # Save signature on a final checklist item (or as part of the order)
    # Find signature checklist item
    sig_item = db.query(models.ChecklistItem).filter(
        models.ChecklistItem.work_order_id == wo_id,
        models.ChecklistItem.type == "signature"
    ).first()
    
    closure_details = " | ".join(filter(None, [
        f"Technicien: {technician_name}" if technician_name else None,
        f"Debut: {start_time}" if start_time else None,
        f"Fin: {end_time}" if end_time else None,
        f"Duree: {actual_duration:.2f} h",
        comment,
    ]))

    if sig_item:
        sig_item.checked = True
        sig_item.signature_data = signature
        sig_item.comment = closure_details
    else:
        # Create a new checklist item for signature if none exists
        new_sig = models.ChecklistItem(
            work_order_id=wo_id,
            description="Signature de clôture",
            checked=True,
            type="signature",
            signature_data=signature,
            comment=closure_details
        )
        db.add(new_sig)
        
    if photo:
        filename = save_upload(photo, WORK_ORDER_UPLOAD_DIR, ALLOWED_IMAGE_TYPES, 5 * 1024 * 1024, filename_prefix=f"{wo_id}-")
        db_photo = models.Photo(
            work_order_id=wo_id,
            file_url=f"/uploads/work_orders/{filename}",
            description="Photo de clôture d'intervention"
        )
        db.add(db_photo)
        
    # Release Equipment Status
    if db_wo.equipment.status in ["En panne", "En maintenance"]:
        db_wo.equipment.status = "En marche"
        
    db.commit()
    
    # Audit log
    crud.create_audit_log(db, current_user.id, f"Clôture de l'ordre de travail #{db_wo.id} avec signature", "WorkOrder", db_wo.id)
    
    # Add a success notification
    notify = models.Notification(
        type="maintenance_upcoming",
        message=f"L'ordre de travail #{db_wo.id} sur {db_wo.equipment.name} a été clôturé par {current_user.full_name}."
    )
    db.add(notify)
    db.commit()
    
    return {"success": True, "message": "Ordre de travail clôturé avec succès"}
