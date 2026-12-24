# EMDS World GMAO - Author: BS-MONS
import os
import json
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler
from sqlalchemy import text
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from .core.database import Base, engine, get_db, SessionLocal
from .core import log_config  # initialize logging early
from .core.rate_limit import limiter
from .core import predictive_maintenance
from .models import models
from .core.auth import get_password_hash
from .crud import crud
from .routers import auth, equipments, work_orders, parts, suppliers, dashboard, notifications, admin, system, telemetry, translate, nlp, predictive, assistant

app = FastAPI(
    title="EMDS World API",
    description="Industrial maintenance management API for EMDS World",
    version="1.0"
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

UPLOAD_DIR = Path(os.getenv("GMAO_UPLOAD_DIR", Path(__file__).resolve().parent.parent / "uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST = Path(os.getenv("GMAO_FRONTEND_DIST", PROJECT_ROOT / "frontend" / "dist"))
FRONTEND_ASSETS = FRONTEND_DIST / "assets"
SERVE_FRONTEND = os.getenv("GMAO_SERVE_FRONTEND") == "1" or FRONTEND_DIST.exists()
if SERVE_FRONTEND and FRONTEND_ASSETS.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_ASSETS), name="frontend-assets")

# CORS configuration
CORS_ORIGINS = [origin.strip() for origin in os.getenv("GMAO_CORS_ORIGINS", "http://localhost:5173").split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth.router, prefix="/api")
app.include_router(equipments.router, prefix="/api")
app.include_router(work_orders.router, prefix="/api")
app.include_router(parts.router, prefix="/api")
app.include_router(suppliers.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(notifications.router, prefix="/api")
app.include_router(admin.router, prefix="/api")
app.include_router(system.router, prefix="/api")
app.include_router(telemetry.router, prefix="/api")
app.include_router(translate.router, prefix="/api")
app.include_router(nlp.router, prefix="/api")
app.include_router(predictive.router, prefix="/api")
app.include_router(assistant.router, prefix="/api")

@app.get("/")
def home():
    index_file = FRONTEND_DIST / "index.html"
    if SERVE_FRONTEND and index_file.exists():
        return FileResponse(index_file)
    return {"message": "Welcome to the EMDS World API. See /docs for the Swagger documentation."}


@app.get("/api/health", tags=["system"])
def health_check():
    """Small readiness endpoint for containers, installers, and uptime checks."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc
    return {"status": "ok", "service": "EMDS World API", "version": app.version}

def ensure_user_2fa_columns():
    """Add the totp_secret/totp_enabled columns to an existing users table.

    Base.metadata.create_all only creates missing tables, not missing columns
    on tables that already exist, so upgrades to the User model need this
    lightweight patch until the app adopts Alembic-driven migrations end to end.
    """
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return
    existing_columns = {col["name"] for col in inspector.get_columns("users")}
    with engine.begin() as conn:
        if "totp_secret" not in existing_columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN totp_secret VARCHAR(32)"))
        if "totp_enabled" not in existing_columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN totp_enabled BOOLEAN DEFAULT FALSE"))
        if "email_otp_enabled" not in existing_columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN email_otp_enabled BOOLEAN DEFAULT FALSE"))
        if "phone" not in existing_columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN phone VARCHAR(30)"))


def ensure_performance_indexes():
    """Add indexes for columns that models.py now marks index=True.

    Base.metadata.create_all does not add indexes to columns on tables that
    already exist, so newly-indexed columns need the same kind of lightweight
    startup patch as ensure_user_2fa_columns() until this app adopts
    Alembic-driven migrations end to end.
    """
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    existing_indexes = {
        table: {idx["name"] for idx in inspector.get_indexes(table)}
        for table in inspector.get_table_names()
    }
    wanted = [
        ("ix_equipments_status", "equipments", "status"),
        ("ix_work_orders_type", "work_orders", "type"),
        ("ix_work_orders_status", "work_orders", "status"),
        ("ix_purchase_orders_status", "purchase_orders", "status"),
        ("ix_notifications_is_read", "notifications", "is_read"),
        ("ix_notifications_created_at", "notifications", "created_at"),
    ]
    with engine.begin() as conn:
        for index_name, table, column in wanted:
            if table not in existing_indexes or index_name in existing_indexes[table]:
                continue
            conn.execute(text(f"CREATE INDEX IF NOT EXISTS {index_name} ON {table} ({column})"))


# DB Seeding on Startup
@app.on_event("startup")
def startup_db_seed():
    # Create tables
    Base.metadata.create_all(bind=engine)
    ensure_user_2fa_columns()
    ensure_performance_indexes()

    # Start telemetry background task
    import asyncio
    asyncio.create_task(telemetry.telemetry_background_loop())
    asyncio.create_task(alerts_background_loop())

    # Check if database needs seeding
    db = next(get_db())
    try:
        # Backfill machines created before automatic QR identifiers existed.
        db.query(models.Equipment).filter(
            (models.Equipment.qr_code.is_(None)) | (models.Equipment.qr_code == "")
        ).update({models.Equipment.qr_code: models.Equipment.equipment_id}, synchronize_session=False)
        db.commit()
        if db.query(models.Role).count() == 0:
            seed_data(db)
        elif db.query(models.User).count() == 0:
            seed_default_users(db)
        materialize_due_maintenance(db)
        materialize_annual_week_planning(db)
        sync_system_notifications(db)
    finally:
        db.close()


def seed_default_users(db: Session):
    credentials = [
        ("admin", "admin@gmao-system.com", "Jean Administrateur", "admin", "Admin"),
        ("manager", "manager@gmao-system.com", "Pierre Responsable", "manager", "Responsable Maintenance"),
        ("tech1", "tech1@gmao-system.com", "Lucas Technicien", "tech", "Technicien"),
        ("tech2", "tech2@gmao-system.com", "Sophie Technicienne", "tech", "Technicien"),
    ]
    roles = {role.name: role for role in db.query(models.Role).all()}
    for username, email, full_name, password, role_name in credentials:
        role = roles.get(role_name)
        if role:
            db.add(
                models.User(
                    username=username,
                    email=email,
                    full_name=full_name,
                    hashed_password=get_password_hash(password),
                    role_id=role.id,
                )
            )
    db.commit()


def materialize_due_maintenance(db: Session):
    for plan in db.query(models.MaintenancePlan).all():
        if not plan.checklist_template:
            continue
        try:
            payload = json.loads(plan.checklist_template)
        except (TypeError, json.JSONDecodeError):
            continue
        items = payload.get("items") or []
        if not items:
            continue
        existing = db.query(models.WorkOrder).filter(
            models.WorkOrder.equipment_id == plan.equipment_id,
            models.WorkOrder.title == plan.title,
            models.WorkOrder.scheduled_date == plan.next_due,
        ).first()
        if existing:
            continue
        order = models.WorkOrder(
            title=plan.title,
            description=f"Genere automatiquement depuis le plan de maintenance #{plan.id}.",
            type="Préventive",
            status="Planifiée",
            priority="Moyenne",
            scheduled_date=plan.next_due,
            estimated_duration=None,
            equipment_id=plan.equipment_id,
        )
        db.add(order)
        db.flush()
        for item in items:
            description = item.get("description") if isinstance(item, dict) else str(item)
            if description:
                db.add(
                    models.ChecklistItem(
                        work_order_id=order.id,
                        description=description,
                        checked=False,
                        type=item.get("type", "checkbox") if isinstance(item, dict) else "checkbox",
                        comment=f"Outillage: {item.get('tools')}" if isinstance(item, dict) and item.get("tools") else None,
                    )
                )
    db.commit()


def materialize_annual_week_planning(db: Session):
    """Create executable work orders from recurring ISO-week assignments.

    Source planning gives a week, not a day. Each machine therefore receives a
    stable Monday-Friday slot derived from its id, at 09:00. The distribution is
    deterministic, so the same machine keeps the same weekday every year.
    """
    current_year = datetime.now().year
    technicians = db.query(models.User).join(models.Role).filter(
        models.Role.name == "Technicien",
        models.User.is_active == True,
    ).order_by(models.User.id).all()

    plans = db.query(models.MaintenancePlan).all()
    checklist_by_equipment = {}
    annual_plans = []
    for plan in plans:
        try:
            payload = json.loads(plan.checklist_template or "{}")
        except (TypeError, json.JSONDecodeError):
            continue
        items = payload.get("items") or []
        if items and plan.equipment_id not in checklist_by_equipment:
            checklist_by_equipment[plan.equipment_id] = items
        if payload.get("recurring_annually") and payload.get("events"):
            annual_plans.append((plan, payload))

    created = 0
    for year in (current_year, current_year + 1):
        for plan, payload in annual_plans:
            weekday = (plan.equipment_id % 5) + 1
            for event in payload.get("events", []):
                week = int(event.get("week", 0))
                if not 1 <= week <= 53:
                    continue
                try:
                    scheduled_date = datetime.fromisocalendar(year, week, weekday).replace(hour=9)
                except ValueError:
                    continue
                code = str(event.get("code") or "MAINT").upper()
                title = f"{code} - {event.get('label') or 'Maintenance planifiee'}"
                existing = db.query(models.WorkOrder).filter(
                    models.WorkOrder.equipment_id == plan.equipment_id,
                    models.WorkOrder.scheduled_date == scheduled_date,
                    models.WorkOrder.title == title,
                ).first()
                if existing:
                    continue
                technician = technicians[(plan.equipment_id + week) % len(technicians)] if technicians else None
                order = models.WorkOrder(
                    title=title,
                    description=f"Planification annuelle automatique, semaine ISO {week}, annee {year}.",
                    type="Prédictive" if str(event.get("maintenance_type", "")).lower().startswith("predict") else "Préventive",
                    status="Planifiée",
                    priority="Moyenne",
                    scheduled_date=scheduled_date,
                    equipment_id=plan.equipment_id,
                    assigned_tech_id=technician.id if technician else None,
                )
                db.add(order)
                db.flush()
                for item in checklist_by_equipment.get(plan.equipment_id, []):
                    description = item.get("description") if isinstance(item, dict) else str(item)
                    if description:
                        db.add(models.ChecklistItem(
                            work_order_id=order.id,
                            description=description,
                            checked=False,
                            type=item.get("type", "checkbox") if isinstance(item, dict) else "checkbox",
                        ))
                created += 1
    db.commit()
    return created


def sync_system_notifications(db: Session):
    now = datetime.now()
    upcoming_limit = now + timedelta(days=30)

    def add_once(notification_type, message):
        exists = db.query(models.Notification).filter(models.Notification.message == message).first()
        if not exists:
            db.add(models.Notification(type=notification_type, message=message))
            return True
        return False

    for plan in db.query(models.MaintenancePlan).all():
        if plan.next_due < now:
            add_once("maintenance_overdue", f"Maintenance en retard: {plan.equipment.name} - {plan.title} ({plan.next_due:%d/%m/%Y}).")
        elif plan.next_due <= upcoming_limit:
            add_once("maintenance_upcoming", f"Maintenance a venir: {plan.equipment.name} - {plan.title} ({plan.next_due:%d/%m/%Y}).")

    for order in db.query(models.WorkOrder).filter(
        models.WorkOrder.assigned_tech_id.isnot(None),
        models.WorkOrder.closed_at.is_(None),
        models.WorkOrder.scheduled_date >= now - timedelta(days=7),
        models.WorkOrder.scheduled_date <= upcoming_limit,
    ).all():
        label = "Intervention en retard" if order.scheduled_date < now else "Intervention a venir"
        notification_type = "maintenance_overdue" if order.scheduled_date < now else "maintenance_upcoming"
        add_once(notification_type, f"{order.assigned_tech.full_name}: {label.lower()} #{order.id} sur {order.equipment.name} ({order.scheduled_date:%d/%m/%Y a %H:%M}).")

    for equipment in db.query(models.Equipment).filter(models.Equipment.date_warranty_end.isnot(None)).all():
        if now <= equipment.date_warranty_end <= now + timedelta(days=60):
            add_once("warranty_expiring", f"Garantie bientot expiree: {equipment.name} ({equipment.date_warranty_end:%d/%m/%Y}).")

    for part in db.query(models.SparePart).filter(models.SparePart.quantity <= models.SparePart.min_stock).all():
        add_once("stock_low", f"Stock bas: {part.name} ({part.code}), quantite {part.quantity}, seuil {part.min_stock}.")

    for equipment in db.query(models.Equipment).all():
        prediction = predictive_maintenance.predict_for_equipment(db, equipment)
        if prediction["risk_level"] in ("Élevée", "Critique"):
            msg = f"Risque de panne {prediction['risk_level'].lower()} détecté : {equipment.name} ({equipment.equipment_id})."
            if add_once("predictive_risk", msg):
                crud.notify_roles_email(db, ["Admin", "Responsable Maintenance"], "Alerte prédictive GMAO", msg)

    db.commit()


async def alerts_background_loop():
    import asyncio
    while True:
        try:
            db = SessionLocal()
            try:
                sync_system_notifications(db)
            finally:
                db.close()
        except Exception as e:
            print("Error in alerts loop:", e)
        await asyncio.sleep(900)  # 15 minutes

def seed_data(db: Session):
    print("Seeding database with mock data...")
    
    # 1. Roles
    role_admin = models.Role(name="Admin", permissions="all")
    role_manager = models.Role(name="Responsable Maintenance", permissions="create,read,update,delete_equipments,assign_tech,validate")
    role_tech = models.Role(name="Technicien", permissions="read_work_orders,check_list,close_work_order")
    db.add_all([role_admin, role_manager, role_tech])
    db.commit()
    
    # 2. Users
    user_admin = models.User(
        username="admin",
        email="admin@gmao-system.com",
        hashed_password=get_password_hash("admin"),
        full_name="Jean Administrateur",
        role_id=role_admin.id
    )
    user_manager = models.User(
        username="manager",
        email="manager@gmao-system.com",
        hashed_password=get_password_hash("manager"),
        full_name="Pierre Responsable",
        role_id=role_manager.id
    )
    user_tech1 = models.User(
        username="tech1",
        email="tech1@gmao-system.com",
        hashed_password=get_password_hash("tech"),
        full_name="Lucas Technicien",
        role_id=role_tech.id
    )
    user_tech2 = models.User(
        username="tech2",
        email="tech2@gmao-system.com",
        hashed_password=get_password_hash("tech"),
        full_name="Sophie Technicienne",
        role_id=role_tech.id
    )
    db.add_all([user_admin, user_manager, user_tech1, user_tech2])
    db.commit()
    
    # 3. Categories, Departments, Locations
    cats = [
        models.Category(name="Moteurs & Pompes"),
        models.Category(name="Électronique & Automatisme"),
        models.Category(name="Chauffage & Vapeur"),
        models.Category(name="Convoyeurs & Logistique")
    ]
    deps = [
        models.Department(name="Atelier Assemblage"),
        models.Department(name="Atelier Emballage"),
        models.Department(name="Centrale Énergétique"),
        models.Department(name="Entrepôt Logistique")
    ]
    locs = [
        models.Location(name="Zone A1"),
        models.Location(name="Zone A2"),
        models.Location(name="Local Technique 1"),
        models.Location(name="Hangar B")
    ]
    db.add_all(cats + deps + locs)
    db.commit()
    
    # 4. Suppliers
    sup1 = models.Supplier(
        name="Atlas Copco Service",
        address="10 Rue des Compresseurs, Paris",
        contact_name="Marc Lambert",
        email="contact@atlascopco.fr",
        phone="01 45 88 90 22",
        website="https://www.atlascopco.com",
        delivery_time=4,
        rating=4.8
    )
    sup2 = models.Supplier(
        name="Schneider Parts",
        address="25 Boulevard de l'Électricité, Lyon",
        contact_name="Julie Martin",
        email="support@schneider-electric.fr",
        phone="04 72 15 30 40",
        website="https://www.se.com",
        delivery_time=3,
        rating=4.5
    )
    sup3 = models.Supplier(
        name="KSB France",
        address="4 Avenue des Pompes, Lille",
        contact_name="Alain Dupont",
        email="service@ksb-france.fr",
        phone="03 20 55 11 00",
        website="https://www.ksb.com",
        delivery_time=6,
        rating=4.2
    )
    db.add_all([sup1, sup2, sup3])
    db.commit()
    
    # 5. Spare Parts
    p1 = models.SparePart(
        code="SP-001",
        name="Roulement à billes SKF 6204",
        description="Roulement à billes haute vitesse pour moteurs et pompes",
        quantity=25,
        min_stock=10,
        max_stock=100,
        location="Étagère A - Tiroir 3",
        price=15.50,
        lead_time=3,
        supplier_id=sup3.id
    )
    p2 = models.SparePart(
        code="SP-002",
        name="Filtre à huile Atlas Copco 1613",
        description="Filtre à huile d'origine pour compresseur AC-2000X",
        quantity=4,  # Stock bas intentionnel pour déclencher une alerte
        min_stock=5,
        max_stock=30,
        location="Étagère B - Tiroir 1",
        price=45.00,
        lead_time=4,
        supplier_id=sup1.id
    )
    p3 = models.SparePart(
        code="SP-003",
        name="Relais Thermique Schneider LRD08",
        description="Relais thermique de protection moteur 2.5-4A",
        quantity=12,
        min_stock=5,
        max_stock=25,
        location="Étagère C - Armoire Électrique",
        price=32.80,
        lead_time=2,
        supplier_id=sup2.id
    )
    p4 = models.SparePart(
        code="SP-004",
        name="Joint d'étanchéité Viton 80mm",
        description="Joint haute température pour pompes centrifuges",
        quantity=8,
        min_stock=10, # Stock bas intentionnel pour déclencher une alerte
        max_stock=50,
        location="Étagère A - Tiroir 12",
        price=8.90,
        lead_time=5,
        supplier_id=sup3.id
    )
    db.add_all([p1, p2, p3, p4])
    db.commit()
    
    # 6. Equipments
    eq1 = models.Equipment(
        equipment_id="EQ-001",
        name="Compresseur d'Air AC-2000X",
        qr_code="EQ-001",
        barcode="100000001",
        serial_number="SN-2000X-9982",
        asset_number="AS-10029",
        model="AC-2000X",
        manufacturer="Atlas Copco",
        category_id=cats[0].id, # Moteurs & Pompes
        department_id=deps[2].id, # Centrale Énergétique
        location_id=locs[2].id, # Local Technique 1
        production_line="Ligne Utilités",
        supplier_id=sup1.id,
        date_manufactured=datetime(2023, 5, 12),
        date_purchased=datetime(2023, 6, 20),
        date_installed=datetime(2023, 7, 1),
        date_warranty_end=datetime(2026, 7, 1),
        status="En marche",
        description="Fournit l'air comprimé pour toute l'usine.",
        notes="Vérifier la pression d'huile tous les lundis."
    )
    eq2 = models.Equipment(
        equipment_id="EQ-002",
        name="Pompe Centrifuge KSB",
        qr_code="EQ-002",
        barcode="100000002",
        serial_number="SN-KSB-38291",
        asset_number="AS-10030",
        model="P-300 Centrifugal",
        manufacturer="KSB",
        category_id=cats[0].id,
        department_id=deps[0].id,
        location_id=locs[0].id,
        production_line="Ligne Assemblage A",
        supplier_id=sup3.id,
        date_manufactured=datetime(2022, 10, 5),
        date_purchased=datetime(2022, 11, 10),
        date_installed=datetime(2022, 11, 15),
        date_warranty_end=datetime(2025, 11, 15),
        status="En maintenance", # En maintenance pour tests
        description="Pompe de circulation du circuit de refroidissement.",
        notes="Sensible aux vibrations à haute vitesse."
    )
    eq3 = models.Equipment(
        equipment_id="EQ-003",
        name="Bras Robotisé ABB",
        qr_code="EQ-003",
        barcode="100000003",
        serial_number="SN-ABB-4421-2",
        asset_number="AS-10031",
        model="IRB 2600",
        manufacturer="ABB",
        category_id=cats[1].id, # Électronique & Automatisme
        department_id=deps[1].id, # Atelier Emballage
        location_id=locs[1].id, # Zone A2
        production_line="Ligne Emballage B",
        supplier_id=sup2.id,
        date_manufactured=datetime(2024, 1, 10),
        date_purchased=datetime(2024, 2, 15),
        date_installed=datetime(2024, 2, 28),
        date_warranty_end=datetime(2027, 2, 28),
        status="En panne", # En panne pour déclencher des actions
        description="Robot de palettisation automatique en bout de ligne.",
        notes="Lubrifier les axes de rotation tous les 6 mois."
    )
    eq4 = models.Equipment(
        equipment_id="EQ-004",
        name="Convoyeur principal",
        qr_code="EQ-004",
        barcode="100000004",
        serial_number="SN-SHN-9902",
        asset_number="AS-10032",
        model="Conv-Belt-v4",
        manufacturer="Schneider Electric",
        category_id=cats[3].id, # Convoyeurs & Logistique
        department_id=deps[0].id, # Atelier Assemblage
        location_id=locs[0].id, # Zone A1
        production_line="Ligne Assemblage A",
        supplier_id=sup2.id,
        date_manufactured=datetime(2021, 8, 12),
        date_purchased=datetime(2021, 9, 2),
        date_installed=datetime(2021, 9, 15),
        date_warranty_end=datetime(2024, 9, 15),
        status="En marche",
        description="Tapis roulant d'approvisionnement des pièces d'assemblage.",
        notes="Bruit anormal signalé récemment au niveau du roulement moteur."
    )
    db.add_all([eq1, eq2, eq3, eq4])
    db.commit()
    
    # Establish spare part compatibility
    eq1.spare_parts.append(p2)
    eq2.spare_parts.append(p1)
    eq2.spare_parts.append(p4)
    eq3.spare_parts.append(p3)
    eq4.spare_parts.append(p1)
    eq4.spare_parts.append(p3)
    db.commit()
    
    # 7. Work Orders (Interventions)
    # Today is July 2nd, 2026.
    now = datetime(2026, 7, 2, 11, 0, 0)
    
    # Completed Work Order in the past
    wo1 = models.WorkOrder(
        title="Entretien trimestriel compresseur",
        description="Vidange d'huile, remplacement du filtre à huile SP-002, nettoyage des filtres à air.",
        type="Préventive",
        status="Terminée",
        priority="Moyenne",
        scheduled_date=now - timedelta(days=5),
        estimated_duration=3.0,
        actual_duration=2.5,
        closed_at=now - timedelta(days=5),
        equipment_id=eq1.id,
        assigned_tech_id=user_tech1.id
    )
    db.add(wo1)
    db.commit()
    
    # Work items for completed order
    wo1_items = [
        models.ChecklistItem(work_order_id=wo1.id, description="Vérification visuelle générale", checked=True, type="checkbox"),
        models.ChecklistItem(work_order_id=wo1.id, description="Vidange d'huile usagée", checked=True, type="checkbox"),
        models.ChecklistItem(work_order_id=wo1.id, description="Remplacement du filtre à huile SP-002", checked=True, type="checkbox"),
        models.ChecklistItem(work_order_id=wo1.id, description="Mesure de température de fonctionnement", checked=True, type="number", numeric_value=68.5, numeric_unit="°C"),
        models.ChecklistItem(work_order_id=wo1.id, description="Test de pression après démarrage", checked=True, type="pass_fail", pass_fail="Pass"),
        models.ChecklistItem(work_order_id=wo1.id, description="Signature technicien", checked=True, type="signature", signature_data="[SIGNATURE_LUCAS]")
    ]
    db.add_all(wo1_items)
    db.commit()
    
    # Work Order In Progress (Aujourd'hui)
    wo2 = models.WorkOrder(
        title="Remplacement roulement pompe centrifuge",
        description="Le roulement SKF 6204 fait un bruit métallique. Démonter la pompe, remplacer la pièce SP-001 et remonter.",
        type="Corrective",
        status="En cours",
        priority="Haute",
        scheduled_date=now,
        estimated_duration=4.0,
        equipment_id=eq2.id,
        assigned_tech_id=user_tech2.id
    )
    db.add(wo2)
    db.commit()
    
    wo2_items = [
        models.ChecklistItem(work_order_id=wo2.id, description="Consignation électrique de la pompe", checked=True, type="checkbox"),
        models.ChecklistItem(work_order_id=wo2.id, description="Démontage du carter de protection", checked=True, type="checkbox"),
        models.ChecklistItem(work_order_id=wo2.id, description="Remplacement du roulement défectueux", checked=False, type="checkbox"),
        models.ChecklistItem(work_order_id=wo2.id, description="Vérification de l'alignement de l'arbre", checked=False, type="pass_fail"),
        models.ChecklistItem(work_order_id=wo2.id, description="Signature numérique de clôture", checked=False, type="signature")
    ]
    db.add_all(wo2_items)
    db.commit()
    
    # Work Order Scheduled (Futur proche - Lundi prochain)
    wo3 = models.WorkOrder(
        title="Calibration capteurs robot ABB",
        description="Recalibrer les axes rotatifs suite à une dérive mineure constatée lors de la palettisation.",
        type="Prédictive",
        status="Planifiée",
        priority="Moyenne",
        scheduled_date=now + timedelta(days=4), # Lundi 6 Juillet 2026
        estimated_duration=2.0,
        equipment_id=eq3.id,
        assigned_tech_id=user_tech1.id
    )
    db.add(wo3)
    db.commit()
    
    wo3_items = [
        models.ChecklistItem(work_order_id=wo3.id, description="Nettoyage des axes du bras", checked=False, type="checkbox"),
        models.ChecklistItem(work_order_id=wo3.id, description="Mesure d'écart de positionnement (X, Y, Z)", checked=False, type="number", numeric_unit="mm"),
        models.ChecklistItem(work_order_id=wo3.id, description="Chargement du nouveau profil de calibration", checked=False, type="checkbox"),
        models.ChecklistItem(work_order_id=wo3.id, description="Signature de conformité", checked=False, type="signature")
    ]
    db.add_all(wo3_items)
    db.commit()

    # Urgent Work Order (Créée à l'instant - Machine en panne)
    wo4 = models.WorkOrder(
        title="Dépannage arrêt critique bras robotisé ABB",
        description="Le bras robotisé ABB s'est arrêté brusquement en affichant un code d'erreur électrique. Production bloquée.",
        type="Urgente",
        status="Planifiée",
        priority="Critique",
        scheduled_date=now,
        estimated_duration=2.0,
        equipment_id=eq3.id,
        assigned_tech_id=user_tech2.id
    )
    db.add(wo4)
    db.commit()
    
    wo4_items = [
        models.ChecklistItem(work_order_id=wo4.id, description="Vérification des fusibles de l'armoire électrique", checked=False, type="checkbox"),
        models.ChecklistItem(work_order_id=wo4.id, description="Mesure de tension de commande (24Vcc)", checked=False, type="number", numeric_unit="Vcc"),
        models.ChecklistItem(work_order_id=wo4.id, description="Remplacement du relais défectueux", checked=False, type="checkbox"),
        models.ChecklistItem(work_order_id=wo4.id, description="Test de redémarrage complet", checked=False, type="pass_fail"),
        models.ChecklistItem(work_order_id=wo4.id, description="Signature de clôture", checked=False, type="signature")
    ]
    db.add_all(wo4_items)
    db.commit()
    
    # 8. Notifications
    n1 = models.Notification(
        type="stock_low",
        message="Stock bas détecté pour la pièce 'Filtre à huile Atlas Copco 1613' (SP-002). Restant: 4 (Seuil: 5)."
    )
    n2 = models.Notification(
        type="machine_down",
        message="Panne critique sur équipement : Bras Robotisé ABB (EQ-003). Ligne de production arrêtée !"
    )
    n3 = models.Notification(
        type="approval_required",
        message="Demande d'approbation d'achat requise pour Bon de Commande BC-20260702-2 (Ravitaillement SP-002)."
    )
    db.add_all([n1, n2, n3])
    db.commit()
    
    # 9. Purchase Order (Linked to the stock alert)
    po1 = models.PurchaseOrder(
        order_number="BC-20260702-2",
        supplier_id=sup1.id,
        status="Besoin", # En attente d'approbation
        total_amount=1170.0 # 26 pieces * 45 EUR
    )
    db.add(po1)
    db.commit()
    db.refresh(po1)
    
    po1_item = models.PurchaseOrderItem(
        purchase_order_id=po1.id,
        spare_part_id=p2.id,
        quantity=26,
        unit_price=45.0
    )
    db.add(po1_item)
    db.commit()
    
    # 10. Audit Logs
    l1 = models.AuditLog(
        user_id=user_admin.id,
        action="Initialisation du système GMAO et import des données initiales",
        timestamp=now - timedelta(days=10)
    )
    l2 = models.AuditLog(
        user_id=user_manager.id,
        action="Modification du statut de l'équipement EQ-002 (En maintenance)",
        target_type="Equipment",
        target_id=eq2.id,
        timestamp=now - timedelta(hours=3)
    )
    l3 = models.AuditLog(
        user_id=user_tech1.id,
        action="Clôture de l'ordre de travail #1 : Entretien trimestriel compresseur",
        target_type="WorkOrder",
        target_id=wo1.id,
        timestamp=now - timedelta(days=5)
    )
    db.add_all([l1, l2, l3])
    db.commit()
    
    print("Database seeding completed.")


@app.get("/{full_path:path}", include_in_schema=False)
def serve_frontend_app(full_path: str):
    if full_path.startswith(("api/", "uploads/")):
        raise HTTPException(status_code=404, detail="Not Found")

    if not SERVE_FRONTEND:
        raise HTTPException(status_code=404, detail="Not Found")

    requested_file = FRONTEND_DIST / full_path
    if requested_file.is_file():
        return FileResponse(requested_file)

    index_file = FRONTEND_DIST / "index.html"
    if index_file.exists():
        return FileResponse(index_file)

    raise HTTPException(status_code=404, detail="Frontend build not found. Run npm run build in frontend first.")
