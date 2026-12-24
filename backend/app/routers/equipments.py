from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session, joinedload, selectinload
from typing import List, Optional
import json
import io
from datetime import datetime, timedelta
from pathlib import Path
from pydantic import BaseModel, Field
from ..core.database import get_db
from ..core.auth import get_current_user, admin_or_manager
from ..core.uploads import save_upload
from ..schemas import schemas
from ..crud import crud
from ..models import models
from scripts import import_machine_list as importer
from scripts import import_annual_machine_planning as planning_importer
from openpyxl import load_workbook
from pypdf import PdfReader

router = APIRouter(prefix="/equipments", tags=["equipments"])

UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads" / "equipment"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ALLOWED_IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
DOCUMENT_DIR = Path(__file__).resolve().parents[2] / "uploads" / "documents"
DOCUMENT_DIR.mkdir(parents=True, exist_ok=True)
ALLOWED_DOCUMENT_TYPES = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
}


class AnnualPlanningEvent(BaseModel):
    week: int = Field(ge=1, le=53)
    code: str = Field(min_length=2, max_length=20)
    maintenance_type: str = "Preventif"
    label: Optional[str] = None


class AnnualPlanningCreate(BaseModel):
    source_year: int = Field(ge=2000, le=2100)
    events: List[AnnualPlanningEvent] = Field(min_length=1)


def _plan_payload(plan):
    payload = {}
    if plan.checklist_template:
        try:
            payload = json.loads(plan.checklist_template)
        except (TypeError, json.JSONDecodeError):
            payload = {"items": [{"description": line} for line in plan.checklist_template.splitlines() if line.strip()]}
    return {
        "id": plan.id,
        "title": plan.title,
        "interval_days": plan.interval_days,
        "last_done": plan.last_done,
        "next_due": plan.next_due,
        "source_sheet": payload.get("sheet"),
        "source_year": payload.get("source_year"),
        "recurring_annually": payload.get("recurring_annually", False),
        "checklist_items": payload.get("items", []),
        "annual_events": payload.get("events", []),
    }


@router.post("/{eq_id}/checklist/import")
async def import_equipment_checklist(
    eq_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    equipment = db.get(models.Equipment, eq_id)
    if not equipment:
        raise HTTPException(status_code=404, detail="Equipement non trouve")
    filename = file.filename or "checklist"
    suffix = Path(filename).suffix.lower()
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Le fichier depasse 10 Mo")

    lines = []
    try:
        if suffix in {".xlsx", ".xlsm"}:
            workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
            for sheet in workbook.worksheets:
                for row in sheet.iter_rows(values_only=True):
                    values = [str(value).strip() for value in row if value is not None and str(value).strip()]
                    if values:
                        lines.append(" - ".join(values))
        elif suffix == ".pdf":
            reader = PdfReader(io.BytesIO(content))
            for page in reader.pages:
                lines.extend(line.strip() for line in (page.extract_text() or "").splitlines() if line.strip())
        else:
            raise HTTPException(status_code=400, detail="Fichier PDF, XLSX ou XLSM requis")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Impossible de lire la checklist: {exc}")

    ignored = {"checklist", "description", "action", "controle", "point de controle", "ok", "nok"}
    unique_lines = []
    for line in lines:
        clean = " ".join(line.split())[:500]
        if len(clean) < 3 or clean.lower() in ignored or clean in unique_lines:
            continue
        unique_lines.append(clean)
    if not unique_lines:
        raise HTTPException(status_code=400, detail="Aucun point de checklist lisible dans ce fichier")

    payload = {
        "source_file": filename,
        "imported_manually": True,
        "items": [{"description": line, "type": "checkbox"} for line in unique_lines[:250]],
    }
    plan = models.MaintenancePlan(
        equipment_id=equipment.id,
        title=f"Checklist importee - {Path(filename).stem}"[:100],
        interval_days=365,
        next_due=datetime.utcnow(),
        checklist_template=json.dumps(payload, ensure_ascii=False),
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return {"success": True, "items_imported": len(payload["items"]), "plan": _plan_payload(plan)}


@router.post("/{eq_id}/annual-planning", status_code=201)
def save_annual_planning(
    eq_id: int,
    planning: AnnualPlanningCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    equipment = db.get(models.Equipment, eq_id)
    if not equipment:
        raise HTTPException(status_code=404, detail="Equipement non trouve")

    title = f"Planning annuel preventif et predictif ({planning.source_year})"
    events = []
    seen = set()
    for event in planning.events:
        code = event.code.strip().upper()
        key = (event.week, code)
        if key in seen:
            continue
        seen.add(key)
        events.append({
            "week": event.week,
            "code": code,
            "maintenance_type": event.maintenance_type.strip() or "Preventif",
            "label": (event.label or planning_importer.CODE_LABELS.get(code) or code).strip(),
        })

    payload = {
        "source": "manual",
        "sheet": equipment.name,
        "source_year": planning.source_year,
        "recurring_annually": True,
        "events": events,
    }
    plan = db.query(models.MaintenancePlan).filter(
        models.MaintenancePlan.equipment_id == equipment.id,
        models.MaintenancePlan.title == title,
    ).first()
    if plan:
        plan.checklist_template = json.dumps(payload, ensure_ascii=False)
        plan.next_due = datetime(planning.source_year, 1, 1)
    else:
        plan = models.MaintenancePlan(
            equipment_id=equipment.id,
            title=title,
            interval_days=365,
            next_due=datetime(planning.source_year, 1, 1),
            checklist_template=json.dumps(payload, ensure_ascii=False),
        )
        db.add(plan)
    db.commit()
    db.refresh(plan)
    return _plan_payload(plan)


@router.post("/planning/import-excel")
def upload_annual_planning(
    file: UploadFile = File(...),
    equipment_id: int = Form(...),
    dry_run: bool = Form(False),
    force: bool = Form(True),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    """Import one workbook schedule into the machine explicitly selected in the UI."""
    import shutil
    import tempfile

    equipment = db.get(models.Equipment, equipment_id)
    if not equipment:
        raise HTTPException(status_code=404, detail="Equipement non trouve")
    suffix = Path(file.filename or "planning.xlsx").suffix.lower()
    if suffix not in {".xlsx", ".xlsm"}:
        raise HTTPException(status_code=400, detail="Fichier Excel .xlsx ou .xlsm requis")
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    try:
        with tmp as handle:
            shutil.copyfileobj(file.file, handle)
        schedules = list(planning_importer.read_schedules(Path(tmp.name)))
        if not schedules:
            raise HTTPException(status_code=400, detail="Aucun planning annuel reconnu dans ce fichier")

        # Machine selection is authoritative. Prefer a matching sheet when the
        # workbook contains several machines; otherwise accept a single sheet.
        normalized_targets = {
            planning_importer.normalized(equipment.name),
            planning_importer.normalized(equipment.equipment_id),
        }
        matching = [schedule for schedule in schedules if schedule["key"] in normalized_targets]
        if matching:
            schedule = matching[0]
        elif len(schedules) == 1:
            schedule = schedules[0]
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Le fichier contient {len(schedules)} plannings. Renommez la feuille avec le nom ou le code de la machine selectionnee.",
            )

        title = f"Planning annuel preventif et predictif ({schedule['source_year']})"
        payload = {
            "source": file.filename,
            "sheet": schedule["sheet"],
            "source_year": schedule["source_year"],
            "recurring_annually": True,
            "events": schedule["events"],
        }
        plan = db.query(models.MaintenancePlan).filter(
            models.MaintenancePlan.equipment_id == equipment.id,
            models.MaintenancePlan.title == title,
        ).first()
        if plan and not force:
            raise HTTPException(status_code=409, detail="Cette machine possede deja un planning pour cette annee")
        if not plan:
            plan = models.MaintenancePlan(
                equipment_id=equipment.id, title=title, interval_days=365,
                next_due=datetime(schedule["source_year"], 1, 1),
            )
            db.add(plan)
        else:
            plan.next_due = datetime(schedule["source_year"], 1, 1)
        plan.checklist_template = json.dumps(payload, ensure_ascii=False)
        if dry_run:
            db.rollback()
        else:
            db.commit()
        return {
            "success": True,
            "dry_run": dry_run,
            "output": f"{len(schedule['events'])} intervention(s) importee(s) pour {equipment.name} ({equipment.equipment_id}).",
        }
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def _health_score(equipment, work_orders, next_due):
    """Score a machine's health 0-100 from failure history, downtime, overdue
    preventive maintenance, and current status. Higher is healthier."""
    score = 100.0
    failures = [wo for wo in work_orders if wo.type in ("Corrective", "Urgente")]
    score -= min(40, len(failures) * 8)
    downtime_hours = sum(wo.actual_duration or 0 for wo in failures)
    score -= min(20, downtime_hours)
    if next_due and next_due < datetime.utcnow():
        score -= 15
    if equipment.status == "En panne":
        score -= 20
    elif equipment.status == "En maintenance":
        score -= 5
    score = max(0, min(100, round(score)))

    if score >= 90:
        label = "Excellent"
    elif score >= 75:
        label = "Bon"
    elif score >= 50:
        label = "À surveiller"
    else:
        label = "Critique"
    return score, label


def _timeline_events(equipment):
    """Chronological (oldest first) events for the equipment history timeline."""
    events = []
    if equipment.date_installed:
        events.append({
            "date": equipment.date_installed,
            "kind": "installation",
            "label": "Installation de la machine",
            "status": None,
        })
    for order in equipment.work_orders:
        events.append({
            "date": order.closed_at or order.scheduled_date,
            "kind": order.type,
            "label": order.title,
            "status": order.status,
        })
    events.sort(key=lambda event: event["date"] or datetime.min)
    return events


def _equipment_overview(equipment):
    plans = sorted(equipment.maintenance_plans, key=lambda plan: plan.next_due)
    next_due = plans[0].next_due if plans else None
    health_score, health_label = _health_score(equipment, equipment.work_orders, next_due)
    return {
        "id": equipment.id,
        "equipment_id": equipment.equipment_id,
        "name": equipment.name,
        "qr_code": equipment.qr_code,
        "barcode": equipment.barcode,
        "photo_main": equipment.photo_main,
        "photos": [
            {
                "id": photo.id,
                "file_url": photo.file_url,
                "caption": photo.caption,
                "is_main": photo.is_main,
                "uploaded_at": photo.uploaded_at,
            }
            for photo in sorted(equipment.photos, key=lambda item: item.uploaded_at)
        ],
        "model": equipment.model,
        "manufacturer": equipment.manufacturer,
        "serial_number": equipment.serial_number,
        "asset_number": equipment.asset_number,
        "date_manufactured": equipment.date_manufactured,
        "date_purchased": equipment.date_purchased,
        "date_installed": equipment.date_installed,
        "date_warranty_end": equipment.date_warranty_end,
        "production_line": equipment.production_line,
        "status": equipment.status,
        "description": equipment.description,
        "notes": equipment.notes,
        "category": {"id": equipment.category.id, "name": equipment.category.name} if equipment.category else None,
        "department": {"id": equipment.department.id, "name": equipment.department.name} if equipment.department else None,
        "supplier": {"id": equipment.supplier.id, "name": equipment.supplier.name} if equipment.supplier else None,
        "location": {"id": equipment.location.id, "name": equipment.location.name} if equipment.location else None,
        "next_maintenance": next_due,
        "health_score": health_score,
        "health_label": health_label,
        "timeline": _timeline_events(equipment),
        "maintenance_plans": [_plan_payload(plan) for plan in plans],
        "maintenance_history": [
            {
                "id": order.id,
                "title": order.title,
                "type": order.type,
                "status": order.status,
                "priority": order.priority,
                "scheduled_date": order.scheduled_date,
                "closed_at": order.closed_at,
                "report_available": order.closed_at is not None,
                "report_url": f"/reports/work-orders/{order.id}.pdf" if order.closed_at else None,
                "actual_duration": order.actual_duration,
                "technician": order.assigned_tech.full_name if order.assigned_tech else None,
                "technician_username": order.assigned_tech.username if order.assigned_tech else None,
            }
            for order in sorted(equipment.work_orders, key=lambda item: item.closed_at or item.scheduled_date, reverse=True)
            if order.closed_at is not None
        ],
        "documents": [
            {
                "id": document.id,
                "name": document.name,
                "type": document.type,
                "file_url": document.file_url,
                "uploaded_at": document.uploaded_at,
            }
            for document in sorted(equipment.documents, key=lambda item: item.uploaded_at, reverse=True)
        ],
        "spare_parts": [
            {
                "id": part.id,
                "code": part.code,
                "name": part.name,
                "quantity": part.quantity,
                "min_stock": part.min_stock,
                "location": part.location,
            }
            for part in equipment.spare_parts
        ],
    }

@router.get("/", response_model=List[schemas.Equipment])
def read_equipments(
    q: Optional[str] = None,
    category_id: Optional[int] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return crud.get_equipments(db, q=q, category_id=category_id, status=status, skip=skip, limit=limit)

@router.get("/metadata/categories", response_model=List[schemas.Category])
def read_categories(db: Session = Depends(get_db)):
    return crud.get_categories(db)

@router.get("/metadata/departments", response_model=List[schemas.Department])
def read_departments(db: Session = Depends(get_db)):
    return crud.get_departments(db)

@router.get("/metadata/locations", response_model=List[schemas.Location])
def read_locations(db: Session = Depends(get_db)):
    return crud.get_locations(db)


@router.get("/overview")
def read_equipment_overview(
    q: Optional[str] = None,
    category_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    query = db.query(models.Equipment).options(
        joinedload(models.Equipment.category),
        joinedload(models.Equipment.department),
        joinedload(models.Equipment.supplier),
        joinedload(models.Equipment.location),
        selectinload(models.Equipment.spare_parts),
        selectinload(models.Equipment.maintenance_plans),
        selectinload(models.Equipment.photos),
        selectinload(models.Equipment.documents),
        selectinload(models.Equipment.work_orders).joinedload(models.WorkOrder.assigned_tech),
    )
    if q:
        query = query.filter(
            models.Equipment.name.contains(q)
            | models.Equipment.equipment_id.contains(q)
            | models.Equipment.serial_number.contains(q)
            | models.Equipment.model.contains(q)
        )
    if category_id:
        query = query.filter(models.Equipment.category_id == category_id)
    if status:
        query = query.filter(models.Equipment.status == status)
    equipments = query.order_by(models.Equipment.name).all()
    return [_equipment_overview(equipment) for equipment in equipments]

@router.get("/overview/{eq_id}")
def read_equipment_overview_single(
    eq_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Same shape as GET /overview, for one machine — used by the mobile app's
    detail screen so it doesn't have to fetch the whole fleet to show one."""
    equipment = db.query(models.Equipment).options(
        joinedload(models.Equipment.category),
        joinedload(models.Equipment.department),
        joinedload(models.Equipment.supplier),
        joinedload(models.Equipment.location),
        selectinload(models.Equipment.spare_parts),
        selectinload(models.Equipment.maintenance_plans),
        selectinload(models.Equipment.photos),
        selectinload(models.Equipment.documents),
        selectinload(models.Equipment.work_orders).joinedload(models.WorkOrder.assigned_tech),
    ).filter(models.Equipment.id == eq_id).first()
    if not equipment:
        raise HTTPException(status_code=404, detail="Équipement non trouvé")
    return _equipment_overview(equipment)

@router.get("/{eq_id}", response_model=schemas.Equipment)
def read_equipment(eq_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    db_eq = crud.get_equipment_by_id(db, eq_id)
    if not db_eq:
        raise HTTPException(status_code=404, detail="Équipement non trouvé")
    return db_eq

@router.get("/code/{eq_code}", response_model=schemas.Equipment)
def read_equipment_by_code(eq_code: str, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    db_eq = crud.get_equipment_by_code(db, eq_code)
    if not db_eq:
        raise HTTPException(status_code=404, detail="Équipement avec ce QR/Code-barre non trouvé")
    return db_eq

@router.post("/", response_model=schemas.Equipment, status_code=status.HTTP_201_CREATED)
def create_new_equipment(
    eq: schemas.EquipmentCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager)
):
    # Check duplicate equipment_id
    db_eq = crud.get_equipment_by_code(db, eq.equipment_id)
    if db_eq:
        raise HTTPException(status_code=400, detail="Identifiant équipement déjà utilisé")
    return crud.create_equipment(db, eq, user_id=current_user.id)

@router.put("/{eq_id}", response_model=schemas.Equipment)
def update_existing_equipment(
    eq_id: int,
    eq: schemas.EquipmentUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager)
):
    updated = crud.update_equipment(db, eq_id, eq, user_id=current_user.id)
    if not updated:
        raise HTTPException(status_code=404, detail="Équipement non trouvé")
    return updated

@router.delete("/{eq_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_existing_equipment(
    eq_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager)
):
    deleted = crud.delete_equipment(db, eq_id, user_id=current_user.id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Équipement non trouvé")
    return None


@router.post("/{eq_id}/photo")
def upload_equipment_photo(
    eq_id: int,
    file: UploadFile = File(...),
    caption: Optional[str] = Form(None),
    set_as_main: bool = Form(False),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    equipment = crud.get_equipment_by_id(db, eq_id)
    if not equipment:
        raise HTTPException(status_code=404, detail="Equipement non trouve")

    filename = save_upload(file, UPLOAD_DIR, ALLOWED_IMAGE_TYPES, 5 * 1024 * 1024, filename_prefix=f"{eq_id}-")
    file_url = f"/uploads/equipment/{filename}"
    should_be_main = set_as_main or not equipment.photo_main
    if should_be_main:
        for existing_photo in equipment.photos:
            existing_photo.is_main = False
        equipment.photo_main = file_url
    photo = models.EquipmentPhoto(
        equipment_id=equipment.id,
        file_url=file_url,
        caption=caption,
        is_main=should_be_main,
    )
    db.add(photo)
    db.commit()
    crud.create_audit_log(
        db,
        current_user.id,
        f"Photo mise a jour pour {equipment.equipment_id}",
        "Equipment",
        equipment.id,
    )
    db.refresh(photo)
    return {
        "id": photo.id,
        "file_url": photo.file_url,
        "caption": photo.caption,
        "is_main": photo.is_main,
        "photo_main": equipment.photo_main,
    }


@router.put("/{eq_id}/photos/{photo_id}/main")
def set_main_equipment_photo(
    eq_id: int,
    photo_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    equipment = db.query(models.Equipment).options(joinedload(models.Equipment.photos)).filter(models.Equipment.id == eq_id).first()
    if not equipment:
        raise HTTPException(status_code=404, detail="Equipement non trouve")
    selected = next((photo for photo in equipment.photos if photo.id == photo_id), None)
    if not selected:
        raise HTTPException(status_code=404, detail="Photo non trouvee")
    for photo in equipment.photos:
        photo.is_main = photo.id == photo_id
    equipment.photo_main = selected.file_url
    db.commit()
    return {"photo_main": equipment.photo_main}


@router.delete("/{eq_id}/photos/{photo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_equipment_photo(
    eq_id: int,
    photo_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    equipment = db.query(models.Equipment).options(joinedload(models.Equipment.photos)).filter(models.Equipment.id == eq_id).first()
    if not equipment:
        raise HTTPException(status_code=404, detail="Equipement non trouve")
    photo = next((item for item in equipment.photos if item.id == photo_id), None)
    if not photo:
        raise HTTPException(status_code=404, detail="Photo non trouvee")
    path = Path(__file__).resolve().parents[2] / photo.file_url.lstrip("/")
    was_main = photo.is_main or equipment.photo_main == photo.file_url
    remaining = [item for item in equipment.photos if item.id != photo_id]
    db.delete(photo)
    if was_main:
        replacement = remaining[0] if remaining else None
        equipment.photo_main = replacement.file_url if replacement else None
        if replacement:
            replacement.is_main = True
    db.commit()
    path.unlink(missing_ok=True)
    return None


@router.post("/{eq_id}/documents")
def upload_equipment_document(
    eq_id: int,
    file: UploadFile = File(...),
    document_type: str = Form("Documentation technique"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    equipment = crud.get_equipment_by_id(db, eq_id)
    if not equipment:
        raise HTTPException(status_code=404, detail="Equipement non trouve")
    filename = save_upload(file, DOCUMENT_DIR, ALLOWED_DOCUMENT_TYPES, 20 * 1024 * 1024, filename_prefix=f"{eq_id}-")
    document = models.Document(
        equipment_id=equipment.id,
        name=file.filename or filename,
        type=document_type,
        file_url=f"/uploads/documents/{filename}",
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return {"id": document.id, "name": document.name, "type": document.type, "file_url": document.file_url}


@router.delete("/{eq_id}/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_equipment_document(
    eq_id: int,
    document_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    document = db.query(models.Document).filter(models.Document.id == document_id, models.Document.equipment_id == eq_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document non trouve")
    path = Path(__file__).resolve().parents[2] / document.file_url.lstrip("/")
    db.delete(document)
    db.commit()
    path.unlink(missing_ok=True)
    return None


@router.put("/{eq_id}/spare-parts/{part_id}")
def link_spare_part(
    eq_id: int,
    part_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    equipment = crud.get_equipment_by_id(db, eq_id)
    part = crud.get_spare_part_by_id(db, part_id)
    if not equipment or not part:
        raise HTTPException(status_code=404, detail="Equipement ou piece non trouve")
    if part not in equipment.spare_parts:
        equipment.spare_parts.append(part)
        db.commit()
    return {"linked": True}


@router.delete("/{eq_id}/spare-parts/{part_id}", status_code=status.HTTP_204_NO_CONTENT)
def unlink_spare_part(
    eq_id: int,
    part_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    equipment = crud.get_equipment_by_id(db, eq_id)
    part = crud.get_spare_part_by_id(db, part_id)
    if not equipment or not part:
        raise HTTPException(status_code=404, detail="Equipement ou piece non trouve")
    if part in equipment.spare_parts:
        equipment.spare_parts.remove(part)
        db.commit()
    return None

# OCR plate scanner simulation endpoint
@router.post("/ocr-sim")
def ocr_simulation(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager)
):
    # In a real system we would use pytesseract or EasyOCR.
    # Here we mock it by returning plausible parsed fields depending on the file name or a default mock.
    filename = file.filename.lower()
    
    # Pre-canned mock OCR data for testing
    if "compressor" in filename or "compresseur" in filename:
        data = {
            "model": "AC-2000X",
            "manufacturer": "Atlas Copco",
            "serial_number": "SN-8829471-AC",
            "description": "Compresseur d'air industriel haute pression",
            "name": "Compresseur d'Air AC-2000X"
        }
    elif "pump" in filename or "pompe" in filename:
        data = {
            "model": "P-300 Centrifugal",
            "manufacturer": "KSB",
            "serial_number": "SN-KSB-9021",
            "description": "Pompe centrifuge d'alimentation en eau brute",
            "name": "Pompe Centrifuge KSB"
        }
    else:
        # Default mock
        data = {
            "model": "GEN-500",
            "manufacturer": "Caterpillar",
            "serial_number": "SN-CAT-551029",
            "description": "Générateur diesel de secours usine",
            "name": "Groupe Électrogène CAT"
        }
        
    return {
        "success": True,
        "parsed_fields": data,
        "message": "Plaque signalétique scannée avec succès par OCR (Simulation)"
    }

@router.post("/upload-excel-import")
def upload_excel_import(
    file: UploadFile = File(...),
    dry_run: bool = True,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    """Upload an Excel file and run the `import_machine_list.import_machines` importer.
    Set `dry_run=true` to preview without committing.
    """
    import tempfile
    import io
    import sys
    from pathlib import Path
    import shutil

    # Save uploaded file to a temporary path
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
    try:
        with tmp as f:
            shutil.copyfileobj(file.file, f)

        # Capture stdout from the importer to return as response
        old_stdout = sys.stdout
        buffer = io.StringIO()
        sys.stdout = buffer
        try:
            importer.import_machines(Path(tmp.name), dry_run=dry_run)
        finally:
            sys.stdout = old_stdout

        output = buffer.getvalue()
        return {"success": True, "dry_run": dry_run, "output": output}
    finally:
        try:
            Path(tmp.name).unlink(missing_ok=True)
        except Exception:
            pass


@router.post("/{eq_id}/unscheduled-maintenance", response_model=schemas.WorkOrder, status_code=201)
def create_unscheduled_maintenance(
    eq_id: int,
    title: str = Form("Intervention non planifiée"),
    description: Optional[str] = Form(None),
    priority: str = Form("Critique"),
    problem_occurred_at: Optional[str] = Form(None),
    manual_declaration: bool = Form(True),
    assigned_tech_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Create an unscheduled (corrective) work order for an equipment.

    This endpoint is intended for reporting problems discovered while working
    so a corrective/unscheduled maintenance work order is created immediately.
    """
    equipment = db.get(models.Equipment, eq_id)
    if not equipment:
        raise HTTPException(status_code=404, detail="Equipement non trouve")

    checklist_items = []
    for plan in sorted(equipment.maintenance_plans, key=lambda item: item.next_due or datetime.max):
        for item in _plan_payload(plan).get("checklist_items", []):
            description_value = item.get("description") if isinstance(item, dict) else str(item)
            if not description_value or any(existing.description == description_value for existing in checklist_items):
                continue
            checklist_items.append(schemas.ChecklistItemCreate(
                description=description_value,
                checked=False,
                type=item.get("type", "checkbox") if isinstance(item, dict) else "checkbox",
                numeric_unit=item.get("numeric_unit") if isinstance(item, dict) else None,
            ))

    if not checklist_items:
        checklist_items = [
            schemas.ChecklistItemCreate(description="Securiser et consigner la machine"),
            schemas.ChecklistItemCreate(description="Identifier et documenter la cause de la panne"),
            schemas.ChecklistItemCreate(description="Effectuer la reparation ou la mise en securite"),
            schemas.ChecklistItemCreate(description="Tester le redemarrage et valider le fonctionnement", type="pass_fail"),
        ]

    now = datetime.utcnow()
    incident_time = now
    if problem_occurred_at:
        try:
            incident_time = datetime.fromisoformat(problem_occurred_at)
        except ValueError:
            raise HTTPException(status_code=422, detail="Date et heure du probleme invalides")
    if incident_time > datetime.now() + timedelta(minutes=5):
        raise HTTPException(status_code=422, detail="L'heure du probleme ne peut pas etre dans le futur")
    stored_description = description
    if manual_declaration:
        stored_description = f"[DECLARATION MANUELLE]\nProbleme survenu le: {incident_time.isoformat(timespec='minutes')}\n{description or ''}"
    wo_in = schemas.WorkOrderCreate(
        title=title,
        description=stored_description,
        type="Corrective",
        status="Planifiée",
        priority=priority,
        scheduled_date=incident_time,
        estimated_duration=None,
        equipment_id=eq_id,
        # A Technicien can only ever assign the unscheduled work order to
        # themself -- they can't hand off work to a colleague this way.
        # Admin/Manager may assign to anyone (or leave it unassigned).
        assigned_tech_id=(current_user.id if current_user.role.name == "Technicien" else assigned_tech_id),
        checklist_items=checklist_items,
    )

    db_wo = crud.create_work_order(db, wo_in, user_id=current_user.id)
    return db_wo
