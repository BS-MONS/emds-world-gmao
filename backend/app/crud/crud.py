from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy import func
from datetime import datetime, timedelta
from pathlib import Path
import json
from ..models import models
from ..schemas import schemas
from ..core.auth import get_password_hash
from ..core.email import send_email

UPLOADS_BASE_DIR = Path(__file__).resolve().parents[2]

# Generous default cap for list endpoints that previously returned every row
# unbounded. High enough to be invisible at current data volumes, low enough
# to stop an unbounded response as tables grow.
DEFAULT_LIST_LIMIT = 200


def notify_user_email(user, subject: str, message: str):
    if user and getattr(user, "email", None):
        try:
            return send_email(user.email, subject, message)
        except Exception as exc:
            print(f"Email notification failed for {user.email}: {exc}")
            return {"sent": False, "detail": f"send error: {exc}"}
    return {"sent": False, "detail": "missing user email"}


def notify_roles_email(db: Session, role_names: list[str], subject: str, message: str):
    users = db.query(models.User).join(models.Role).filter(models.Role.name.in_(role_names)).all()
    return [notify_user_email(user, subject, message) for user in users]

# Audit Log Helper
def create_audit_log(db: Session, user_id: int, action: str, target_type: str = None, target_id: int = None):
    db_log = models.AuditLog(
        user_id=user_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        timestamp=datetime.utcnow()
    )
    db.add(db_log)
    db.commit()
    db.refresh(db_log)
    return db_log

# User CRUD
def get_user(db: Session, user_id: int):
    return db.query(models.User).filter(models.User.id == user_id).first()

def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()

def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()

def get_users(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.User).offset(skip).limit(limit).all()

def create_user(db: Session, user: schemas.UserCreate):
    hashed_pwd = get_password_hash(user.password)
    db_user = models.User(
        username=user.username,
        email=user.email,
        phone=user.phone,
        full_name=user.full_name,
        role_id=user.role_id,
        hashed_password=hashed_pwd,
        email_otp_enabled=user.email_otp_enabled,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def update_user(db: Session, user_id: int, updates: schemas.UserUpdate):
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not db_user:
        return None
    data = updates.model_dump(exclude_unset=True)
    if "password" in data:
        password = data.pop("password")
        if password:
            db_user.hashed_password = get_password_hash(password)
    for field, value in data.items():
        setattr(db_user, field, value)
    db.commit()
    db.refresh(db_user)
    return db_user

# Role CRUD
def get_roles(db: Session):
    return db.query(models.Role).all()

# Category / Department / Location
def get_categories(db: Session):
    return db.query(models.Category).all()

def get_departments(db: Session):
    return db.query(models.Department).all()

def get_locations(db: Session):
    return db.query(models.Location).all()

# Equipment CRUD
def get_equipments(db: Session, q: str = None, category_id: int = None, status: str = None, skip: int = 0, limit: int = DEFAULT_LIST_LIMIT):
    query = db.query(models.Equipment).options(
        joinedload(models.Equipment.category),
        joinedload(models.Equipment.department),
        joinedload(models.Equipment.location),
        joinedload(models.Equipment.supplier),
        selectinload(models.Equipment.spare_parts),
    )
    if q:
        query = query.filter(
            (models.Equipment.name.contains(q)) |
            (models.Equipment.equipment_id.contains(q)) |
            (models.Equipment.serial_number.contains(q))
        )
    if category_id:
        query = query.filter(models.Equipment.category_id == category_id)
    if status:
        query = query.filter(models.Equipment.status == status)
    return query.offset(skip).limit(limit).all()

def get_equipment_by_id(db: Session, eq_id: int):
    return db.query(models.Equipment).filter(models.Equipment.id == eq_id).first()

def get_equipment_by_code(db: Session, eq_code: str):
    return db.query(models.Equipment).filter(models.Equipment.equipment_id == eq_code).first()

def create_equipment(db: Session, eq: schemas.EquipmentCreate, user_id: int):
    db_eq = models.Equipment(**eq.model_dump())
    db.add(db_eq)
    db.commit()
    db.refresh(db_eq)
    create_audit_log(db, user_id, f"Création équipement {db_eq.equipment_id} ({db_eq.name})", "Equipment", db_eq.id)
    return db_eq

def update_equipment(db: Session, eq_id: int, eq: schemas.EquipmentUpdate, user_id: int):
    db_eq = get_equipment_by_id(db, eq_id)
    if not db_eq:
        return None
    for key, value in eq.model_dump(exclude_unset=True).items():
        setattr(db_eq, key, value)
    db.commit()
    db.refresh(db_eq)
    create_audit_log(db, user_id, f"Modification équipement {db_eq.equipment_id} ({db_eq.name})", "Equipment", db_eq.id)
    return db_eq

def delete_spare_part(db: Session, part_id: int, user_id: int):
    db_part = get_spare_part_by_id(db, part_id)
    if not db_part:
        return None
    if db.query(models.PurchaseOrderItem).filter(models.PurchaseOrderItem.spare_part_id == part_id).first():
        return "in_use"
    code = db_part.code
    name = db_part.name
    db.delete(db_part)
    db.commit()
    create_audit_log(db, user_id, f"Suppression de la pièce détachée {code} ({name})", "SparePart", part_id)
    return True

def delete_equipment(db: Session, eq_id: int, user_id: int):
    db_eq = get_equipment_by_id(db, eq_id)
    if not db_eq:
        return False
    code = db_eq.equipment_id
    name = db_eq.name

    # Collect file paths before the cascade delete removes the DB rows.
    orphan_files = [UPLOADS_BASE_DIR / photo.file_url.lstrip("/") for photo in db_eq.photos]
    orphan_files += [UPLOADS_BASE_DIR / doc.file_url.lstrip("/") for doc in db_eq.documents]
    for wo in db_eq.work_orders:
        orphan_files += [UPLOADS_BASE_DIR / photo.file_url.lstrip("/") for photo in wo.photos]

    db.delete(db_eq)
    db.commit()

    for path in orphan_files:
        path.unlink(missing_ok=True)

    create_audit_log(db, user_id, f"Suppression équipement {code} ({name})", "Equipment", eq_id)
    return True

# WorkOrder CRUD
def get_work_orders(db: Session, tech_id: int = None, equipment_id: int = None, status: str = None, skip: int = 0, limit: int = DEFAULT_LIST_LIMIT):
    query = db.query(models.WorkOrder).options(
        joinedload(models.WorkOrder.equipment),
        joinedload(models.WorkOrder.assigned_tech),
        selectinload(models.WorkOrder.checklist_items),
        selectinload(models.WorkOrder.photos),
    )
    if tech_id:
        query = query.filter(models.WorkOrder.assigned_tech_id == tech_id)
    if equipment_id:
        query = query.filter(models.WorkOrder.equipment_id == equipment_id)
    if status:
        query = query.filter(models.WorkOrder.status == status)
    return query.offset(skip).limit(limit).all()

def get_work_order_by_id(db: Session, wo_id: int):
    return db.query(models.WorkOrder).options(
        joinedload(models.WorkOrder.equipment).selectinload(models.Equipment.maintenance_plans),
        joinedload(models.WorkOrder.assigned_tech),
        selectinload(models.WorkOrder.checklist_items),
        selectinload(models.WorkOrder.photos),
    ).filter(models.WorkOrder.id == wo_id).first()

def create_work_order(db: Session, wo: schemas.WorkOrderCreate, user_id: int):
    db_wo = models.WorkOrder(
        title=wo.title,
        description=wo.description,
        type=wo.type,
        status=wo.status,
        priority=wo.priority,
        scheduled_date=wo.scheduled_date,
        estimated_duration=wo.estimated_duration,
        equipment_id=wo.equipment_id,
        assigned_tech_id=wo.assigned_tech_id
    )
    db.add(db_wo)
    db.commit()
    db.refresh(db_wo)

    # Create Checklist items
    for item in wo.checklist_items:
        db_item = models.ChecklistItem(
            work_order_id=db_wo.id,
            description=item.description,
            checked=item.checked,
            type=item.type,
            numeric_value=item.numeric_value,
            numeric_unit=item.numeric_unit,
            pass_fail=item.pass_fail,
            comment=item.comment
        )
        db.add(db_item)
    
    db.commit()
    db.refresh(db_wo)
    
    # Audit log
    create_audit_log(db, user_id, f"Création ordre de travail #{db_wo.id}: {db_wo.title}", "WorkOrder", db_wo.id)
    
    # Notify the assigned technician as soon as work is planned.
    if db_wo.assigned_tech:
        notify = models.Notification(
            type="machine_down" if db_wo.priority == "Critique" or db_wo.type == "Urgente" else "maintenance_upcoming",
            message=f"{db_wo.assigned_tech.full_name}: intervention #{db_wo.id} sur {db_wo.equipment.name}, prevue le {db_wo.scheduled_date:%d/%m/%Y a %H:%M}."
        )
        db.add(notify)
        db.commit()
        notify_user_email(db_wo.assigned_tech, "Nouvelle intervention GMAO", notify.message)
        
    return db_wo

def update_work_order(db: Session, wo_id: int, wo: schemas.WorkOrderUpdate, user_id: int):
    db_wo = get_work_order_by_id(db, wo_id)
    if not db_wo:
        return None
    
    # Track status changes for OEE & MTBF & notifications
    old_status = db_wo.status
    
    for key, value in wo.model_dump(exclude_unset=True).items():
        setattr(db_wo, key, value)
    
    if wo.status == "Terminée" and old_status != "Terminée":
        db_wo.closed_at = datetime.utcnow()
        # Also release machine status if it was down
        if db_wo.equipment.status in ["En panne", "En maintenance"]:
            db_wo.equipment.status = "En marche"
            
    db.commit()
    db.refresh(db_wo)
    
    # Audit log
    create_audit_log(db, user_id, f"Modification ordre de travail #{db_wo.id} (Statut: {db_wo.status})", "WorkOrder", db_wo.id)
    
    # Notify on Completed
    if wo.status == "Terminée":
        notify = models.Notification(
            type="maintenance_upcoming",
            message=f"L'intervention #{db_wo.id} sur {db_wo.equipment.name} a été terminée."
        )
        db.add(notify)
        db.commit()
        notify_roles_email(db, ["Admin", "Responsable Maintenance"], "Intervention terminee", notify.message)
        
    return db_wo

# Checklist update
def update_checklist_item(db: Session, item_id: int, checked: bool, val: float = None, pf: str = None, comm: str = None, sig: str = None, p_url: str = None):
    db_item = db.query(models.ChecklistItem).filter(models.ChecklistItem.id == item_id).first()
    if db_item:
        db_item.checked = checked
        if val is not None:
            db_item.numeric_value = val
        if pf is not None:
            db_item.pass_fail = pf
        if comm is not None:
            db_item.comment = comm
        if sig is not None:
            db_item.signature_data = sig
        if p_url is not None:
            db_item.photo_url = p_url
        db.commit()
        db.refresh(db_item)
    return db_item

# SparePart CRUD
def get_spare_parts(db: Session, skip: int = 0, limit: int = DEFAULT_LIST_LIMIT):
    return db.query(models.SparePart).options(joinedload(models.SparePart.supplier)).offset(skip).limit(limit).all()

def get_spare_part_by_id(db: Session, part_id: int):
    return db.query(models.SparePart).filter(models.SparePart.id == part_id).first()

def update_spare_part_stock(db: Session, part_id: int, qty: int, user_id: int):
    db_part = get_spare_part_by_id(db, part_id)
    if not db_part:
        return None
    db_part.quantity = qty
    db.commit()
    db.refresh(db_part)
    
    # Check min stock warning
    if db_part.quantity <= db_part.min_stock:
        # Create notification
        msg = f"Stock bas détecté pour la pièce '{db_part.name}' (Code: {db_part.code}). Restant: {db_part.quantity}."
        db_alert = db.query(models.Notification).filter(models.Notification.message == msg).first()
        if not db_alert:
            notify = models.Notification(
                type="stock_low",
                message=msg
            )
            db.add(notify)
            notify_roles_email(db, ["Admin", "Responsable Maintenance"], "Alerte stock bas GMAO", msg)
            
            # Automatically create a purchase request (Besoins)
            order_num = f"BC-{datetime.utcnow().strftime('%Y%m%d')}-{db_part.id}"
            existing_po = db.query(models.PurchaseOrder).filter(models.PurchaseOrder.order_number == order_num).first()
            if not existing_po and db_part.supplier_id:
                po = models.PurchaseOrder(
                    order_number=order_num,
                    supplier_id=db_part.supplier_id,
                    status="Besoin",
                    total_amount=(db_part.max_stock - db_part.quantity) * db_part.price
                )
                db.add(po)
                db.commit()
                db.refresh(po)
                
                po_item = models.PurchaseOrderItem(
                    purchase_order_id=po.id,
                    spare_part_id=db_part.id,
                    quantity=(db_part.max_stock - db_part.quantity),
                    unit_price=db_part.price
                )
                db.add(po_item)
                db.commit()
        
    db.commit()
    create_audit_log(db, user_id, f"Mise à jour stock pièce {db_part.code}: {qty}", "SparePart", part_id)
    return db_part

# Supplier CRUD
def get_suppliers(db: Session, skip: int = 0, limit: int = DEFAULT_LIST_LIMIT):
    return db.query(models.Supplier).offset(skip).limit(limit).all()

def get_supplier_by_id(db: Session, sup_id: int):
    return db.query(models.Supplier).filter(models.Supplier.id == sup_id).first()

def update_supplier(db: Session, sup_id: int, sup_update, user_id: int):
    db_sup = get_supplier_by_id(db, sup_id)
    if not db_sup:
        return None
    # sup_update is a pydantic model or dict-like
    data = sup_update.model_dump(exclude_unset=True) if hasattr(sup_update, 'model_dump') else dict(sup_update)
    for key, value in data.items():
        setattr(db_sup, key, value)
    db.commit()
    db.refresh(db_sup)
    create_audit_log(db, user_id, f"Mise a jour fournisseur {db_sup.name}", "Supplier", db_sup.id)
    return db_sup

# Purchase Order CRUD
def get_purchase_orders(db: Session, skip: int = 0, limit: int = DEFAULT_LIST_LIMIT):
    return db.query(models.PurchaseOrder).options(
        joinedload(models.PurchaseOrder.supplier),
        selectinload(models.PurchaseOrder.items).joinedload(models.PurchaseOrderItem.spare_part),
    ).offset(skip).limit(limit).all()

def get_purchase_order_by_id(db: Session, po_id: int):
    return db.query(models.PurchaseOrder).filter(models.PurchaseOrder.id == po_id).first()

def update_purchase_order_status(db: Session, po_id: int, status: str, user_id: int):
    db_po = get_purchase_order_by_id(db, po_id)
    if not db_po:
        return None
    db_po.status = status
    if status == "Livré":
        db_po.delivery_date = datetime.utcnow()
        # Add stock quantities to inventory automatically
        for item in db_po.items:
            item.spare_part.quantity += item.quantity
    db.commit()
    db.refresh(db_po)
    
    create_audit_log(db, user_id, f"Mise à jour Bon de Commande {db_po.order_number} (Statut: {status})", "PurchaseOrder", po_id)
    return db_po

# Notifications CRUD
def get_notifications(db: Session, unread_only: bool = False, skip: int = 0, limit: int = DEFAULT_LIST_LIMIT):
    query = db.query(models.Notification)
    if unread_only:
        query = query.filter(models.Notification.is_read == False)
    return query.order_by(models.Notification.created_at.desc()).offset(skip).limit(limit).all()

def mark_notification_read(db: Session, note_id: int):
    note = db.query(models.Notification).filter(models.Notification.id == note_id).first()
    if note:
        note.is_read = True
        db.commit()
        db.refresh(note)
    return note

def get_audit_logs(db: Session, limit: int = 100):
    return db.query(models.AuditLog).order_by(models.AuditLog.timestamp.desc()).limit(limit).all()
