from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Table, Text, event, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
from ..core.database import Base

# Association table for Equipment <-> SparePart compatibility
equipment_spare_part = Table(
    "equipment_spare_part",
    Base.metadata,
    Column("equipment_id", Integer, ForeignKey("equipments.id", ondelete="CASCADE"), primary_key=True),
    Column("spare_part_id", Integer, ForeignKey("spare_parts.id", ondelete="CASCADE"), primary_key=True)
)

class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False)  # Admin, Manager, Technician
    permissions = Column(Text, nullable=True)  # Comma-separated list or JSON

    users = relationship("User", back_populates="role")

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    phone = Column(String(30), nullable=True)
    hashed_password = Column(String(100), nullable=False)
    full_name = Column(String(100), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    totp_secret = Column(String(32), nullable=True)
    totp_enabled = Column(Boolean, default=False)
    email_otp_enabled = Column(Boolean, default=False)

    role = relationship("Role", back_populates="users")
    work_orders = relationship("WorkOrder", back_populates="assigned_tech")
    audit_logs = relationship("AuditLog", back_populates="user")
    email_otps = relationship("EmailOTP", back_populates="user", cascade="all, delete-orphan")


class EmailOTP(Base):
    """Short-lived login confirmation code emailed to the user's address.

    Separate from totp_secret/totp_enabled (authenticator-app 2FA above):
    this is the email-delivered code flow used for admin-created accounts.
    """
    __tablename__ = "email_otps"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    code_hash = Column(String(128), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    consumed = Column(Boolean, default=False)
    attempts = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="email_otps")

class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    equipments = relationship("Equipment", back_populates="category")

class Department(Base):
    __tablename__ = "departments"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    equipments = relationship("Equipment", back_populates="department")

class Location(Base):
    __tablename__ = "locations"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    equipments = relationship("Equipment", back_populates="location")

class Equipment(Base):
    __tablename__ = "equipments"

    id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(String(50), unique=True, index=True, nullable=False) # e.g. EQ-001
    name = Column(String(100), nullable=False)
    qr_code = Column(String(200), nullable=True)
    barcode = Column(String(100), nullable=True)
    serial_number = Column(String(100), nullable=True)
    asset_number = Column(String(100), nullable=True)
    photo_main = Column(String(255), nullable=True)
    
    # Characteristics
    model = Column(String(100), nullable=True)
    manufacturer = Column(String(100), nullable=True)
    category_id = Column(Integer, ForeignKey("categories.id"))
    department_id = Column(Integer, ForeignKey("departments.id"))
    location_id = Column(Integer, ForeignKey("locations.id"))
    production_line = Column(String(100), nullable=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=True)

    # Dates
    date_manufactured = Column(DateTime, nullable=True)
    date_purchased = Column(DateTime, nullable=True)
    date_installed = Column(DateTime, nullable=True)
    date_warranty_end = Column(DateTime, nullable=True)

    # Status: En marche, En maintenance, En panne, Hors service
    status = Column(String(50), default="En marche", index=True)
    description = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)

    category = relationship("Category", back_populates="equipments")
    department = relationship("Department", back_populates="equipments")
    location = relationship("Location", back_populates="equipments")
    supplier = relationship("Supplier", back_populates="equipments")
    
    work_orders = relationship("WorkOrder", back_populates="equipment", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="equipment", cascade="all, delete-orphan")
    photos = relationship("EquipmentPhoto", back_populates="equipment", cascade="all, delete-orphan")
    spare_parts = relationship("SparePart", secondary=equipment_spare_part, back_populates="compatible_equipments")
    maintenance_plans = relationship("MaintenancePlan", back_populates="equipment", cascade="all, delete-orphan")


@event.listens_for(Equipment, "before_insert")
def automatically_assign_equipment_qr(mapper, connection, equipment):
    """Every creation path (form, Excel, scripts) receives a stable QR id."""
    if not equipment.qr_code:
        equipment.qr_code = equipment.equipment_id

class WorkOrder(Base):
    __tablename__ = "work_orders"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    
    # Types: Preventive, Corrective, Predictive, Urgent
    type = Column(String(50), default="Corrective", index=True)
    # Status: Planifiée, En cours, En attente de pièces, Terminée, Annulée
    status = Column(String(50), default="Planifiée", index=True)
    # Priority: Basse, Moyenne, Haute, Critique
    priority = Column(String(50), default="Moyenne")
    
    scheduled_date = Column(DateTime, default=datetime.utcnow)
    estimated_duration = Column(Float, nullable=True)  # in hours
    actual_duration = Column(Float, nullable=True)     # in hours
    closed_at = Column(DateTime, nullable=True)

    equipment_id = Column(Integer, ForeignKey("equipments.id", ondelete="CASCADE"), index=True)
    assigned_tech_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)

    equipment = relationship("Equipment", back_populates="work_orders")
    assigned_tech = relationship("User", back_populates="work_orders")
    checklist_items = relationship("ChecklistItem", back_populates="work_order", cascade="all, delete-orphan")
    photos = relationship("Photo", back_populates="work_order", cascade="all, delete-orphan")

class ChecklistItem(Base):
    __tablename__ = "checklist_items"

    id = Column(Integer, primary_key=True, index=True)
    work_order_id = Column(Integer, ForeignKey("work_orders.id", ondelete="CASCADE"), index=True)
    description = Column(String(255), nullable=False)
    
    checked = Column(Boolean, default=False)
    
    # Custom values for advanced checklists
    type = Column(String(50), default="checkbox") # checkbox, number, select, pass_fail, signature
    numeric_value = Column(Float, nullable=True)
    numeric_unit = Column(String(20), nullable=True)
    pass_fail = Column(String(20), nullable=True) # Pass, Fail, None
    comment = Column(Text, nullable=True)
    signature_data = Column(Text, nullable=True) # Base64 or digital signature
    photo_url = Column(String(255), nullable=True)

    work_order = relationship("WorkOrder", back_populates="checklist_items")

class SparePart(Base):
    __tablename__ = "spare_parts"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    photo = Column(String(255), nullable=True)
    
    quantity = Column(Integer, default=0)
    min_stock = Column(Integer, default=5)
    max_stock = Column(Integer, default=100)
    location = Column(String(100), nullable=True) # Warehouse bin/shelf
    price = Column(Float, default=0.0)
    lead_time = Column(Integer, default=5) # Days to restock
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=True, index=True)

    supplier = relationship("Supplier", back_populates="spare_parts")
    compatible_equipments = relationship("Equipment", secondary=equipment_spare_part, back_populates="spare_parts")

class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False) # Raison sociale
    address = Column(String(255), nullable=True)
    contact_name = Column(String(100), nullable=True)
    email = Column(String(100), nullable=True)
    phone = Column(String(50), nullable=True)
    website = Column(String(255), nullable=True)
    delivery_time = Column(Integer, default=7) # Avg days
    rating = Column(Float, default=5.0) # 1.0 to 5.0

    equipments = relationship("Equipment", back_populates="supplier")
    spare_parts = relationship("SparePart", back_populates="supplier")
    purchase_orders = relationship("PurchaseOrder", back_populates="supplier")

class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String(50), unique=True, nullable=False)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), index=True)
    order_date = Column(DateTime, default=datetime.utcnow)
    delivery_date = Column(DateTime, nullable=True)
    
    # Workflow: Besoin -> Approbation -> Commandé -> Livré -> Installé
    status = Column(String(50), default="Besoin", index=True)
    total_amount = Column(Float, default=0.0)

    supplier = relationship("Supplier", back_populates="purchase_orders")
    items = relationship("PurchaseOrderItem", back_populates="purchase_order", cascade="all, delete-orphan")

class PurchaseOrderItem(Base):
    __tablename__ = "purchase_order_items"

    id = Column(Integer, primary_key=True, index=True)
    purchase_order_id = Column(Integer, ForeignKey("purchase_orders.id", ondelete="CASCADE"), index=True)
    spare_part_id = Column(Integer, ForeignKey("spare_parts.id"))
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)

    purchase_order = relationship("PurchaseOrder", back_populates="items")
    spare_part = relationship("SparePart")

class MaintenancePlan(Base):
    __tablename__ = "maintenance_plans"

    id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipments.id", ondelete="CASCADE"), index=True)
    title = Column(String(100), nullable=False)
    interval_days = Column(Integer, nullable=False)
    last_done = Column(DateTime, nullable=True)
    next_due = Column(DateTime, nullable=False)
    checklist_template = Column(Text, nullable=True) # JSON or newline text template

    equipment = relationship("Equipment", back_populates="maintenance_plans")

class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipments.id", ondelete="CASCADE"), index=True)
    name = Column(String(100), nullable=False)
    type = Column(String(50), nullable=False) # Documentation technique, Document administratif, Médias
    file_url = Column(String(255), nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    equipment = relationship("Equipment", back_populates="documents")

class EquipmentPhoto(Base):
    __tablename__ = "equipment_photos"

    id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipments.id", ondelete="CASCADE"), nullable=False, index=True)
    file_url = Column(String(255), nullable=False)
    caption = Column(String(255), nullable=True)
    is_main = Column(Boolean, default=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    equipment = relationship("Equipment", back_populates="photos")

class Photo(Base):
    __tablename__ = "photos"

    id = Column(Integer, primary_key=True, index=True)
    work_order_id = Column(Integer, ForeignKey("work_orders.id", ondelete="CASCADE"), index=True)
    file_url = Column(String(255), nullable=False)
    description = Column(String(255), nullable=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    work_order = relationship("WorkOrder", back_populates="photos")

class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(String(50), nullable=False) # maintenance_upcoming, stock_low, approval_required, machine_down, warranty_expiring
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(100), nullable=False) # e.g. "Création équipement EQ-001"
    target_type = Column(String(50), nullable=True) # Equipment, WorkOrder, SparePart
    target_id = Column(Integer, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="audit_logs")


class RevokedSession(Base):
    """Persisted session revocation list.

    Replaces an in-process set so that revocation survives restarts and is
    shared across multiple worker processes (each `-w N` worker or replica
    otherwise has its own memory and would honor a token another worker just
    revoked).
    """
    __tablename__ = "revoked_sessions"

    session_id = Column(String(32), primary_key=True)
    revoked_at = Column(DateTime, default=datetime.utcnow)


class SyncOutbox(Base):
    """Durable queue of local changes waiting to be mirrored to Supabase."""
    __tablename__ = "sync_outbox"

    id = Column(Integer, primary_key=True)
    table_name = Column(String(100), nullable=False, index=True)
    record_id = Column(String(100), nullable=False, index=True)
    operation = Column(String(10), nullable=False)
    payload = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    attempts = Column(Integer, default=0, nullable=False)
    last_error = Column(Text, nullable=True)


class SyncSetting(Base):
    __tablename__ = "sync_settings"

    key = Column(String(100), primary_key=True)
    value = Column(Text, nullable=True)


class TranslationCache(Base):
    """Caches machine-translated versions of free-text data (checklist items,
    work order titles, etc.) so the same source string is only sent to the
    translation provider once per target language."""
    __tablename__ = "translation_cache"
    __table_args__ = (UniqueConstraint("source_hash", "target_lang", name="uq_translation_cache_hash_lang"),)

    id = Column(Integer, primary_key=True, index=True)
    source_hash = Column(String(64), nullable=False, index=True)
    target_lang = Column(String(5), nullable=False, index=True)
    source_text = Column(Text, nullable=False)
    translated_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
