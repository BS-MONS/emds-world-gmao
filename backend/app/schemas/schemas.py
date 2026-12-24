from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List
from datetime import datetime

# Token Schemas
class Token(BaseModel):
    access_token: Optional[str] = None
    token_type: Optional[str] = None
    role: Optional[str] = None
    username: Optional[str] = None
    full_name: Optional[str] = None
    two_factor_enabled: bool = False
    requires_email_otp: bool = False
    email_hint: Optional[str] = None

class TokenData(BaseModel):
    username: Optional[str] = None

class EmailOTPVerifyRequest(BaseModel):
    username: str
    code: str

class EmailOTPResendRequest(BaseModel):
    username: str

# Role Schemas
class RoleBase(BaseModel):
    name: str
    permissions: Optional[str] = None

class RoleCreate(RoleBase):
    pass

class Role(RoleBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

# User Schemas
class UserBase(BaseModel):
    username: str
    email: str
    phone: Optional[str] = None
    full_name: str
    role_id: Optional[int] = None

class UserCreate(UserBase):
    password: str
    email_otp_enabled: bool = True

class UserUpdate(BaseModel):
    email: Optional[str] = None
    phone: Optional[str] = None
    full_name: Optional[str] = None
    role_id: Optional[int] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None
    email_otp_enabled: Optional[bool] = None

class User(UserBase):
    id: int
    is_active: bool
    created_at: datetime
    role: Optional[Role] = None
    totp_enabled: bool = False
    email_otp_enabled: bool = False

    model_config = ConfigDict(from_attributes=True)

class TwoFactorSetupResponse(BaseModel):
    secret: str
    otpauth_url: str

class TwoFactorCodeRequest(BaseModel):
    code: str

# Category / Department / Location
class CategoryBase(BaseModel):
    name: str

class Category(CategoryBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

class DepartmentBase(BaseModel):
    name: str

class Department(DepartmentBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

class LocationBase(BaseModel):
    name: str

class Location(LocationBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

# Supplier Schemas
class SupplierBase(BaseModel):
    name: str
    address: Optional[str] = None
    contact_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    delivery_time: Optional[int] = 7
    rating: Optional[float] = 5.0

class SupplierCreate(SupplierBase):
    pass

class SupplierUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    contact_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    delivery_time: Optional[int] = None
    rating: Optional[float] = None

class Supplier(SupplierBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

# SparePart Schemas
class SparePartBase(BaseModel):
    code: str
    name: str
    description: Optional[str] = None
    photo: Optional[str] = None
    quantity: int = 0
    min_stock: int = 5
    max_stock: int = 100
    location: Optional[str] = None
    price: float = 0.0
    lead_time: int = 5
    supplier_id: Optional[int] = None

class SparePartCreate(SparePartBase):
    pass

class SparePartUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    photo: Optional[str] = None
    quantity: Optional[int] = None
    min_stock: Optional[int] = None
    max_stock: Optional[int] = None
    location: Optional[str] = None
    price: Optional[float] = None
    lead_time: Optional[int] = None
    supplier_id: Optional[int] = None

class SparePart(SparePartBase):
    id: int
    supplier: Optional[Supplier] = None
    model_config = ConfigDict(from_attributes=True)

# Equipment Schemas
class EquipmentBase(BaseModel):
    equipment_id: str
    name: str
    qr_code: Optional[str] = None
    barcode: Optional[str] = None
    serial_number: Optional[str] = None
    asset_number: Optional[str] = None
    photo_main: Optional[str] = None
    model: Optional[str] = None
    manufacturer: Optional[str] = None
    category_id: Optional[int] = None
    department_id: Optional[int] = None
    location_id: Optional[int] = None
    production_line: Optional[str] = None
    supplier_id: Optional[int] = None
    date_manufactured: Optional[datetime] = None
    date_purchased: Optional[datetime] = None
    date_installed: Optional[datetime] = None
    date_warranty_end: Optional[datetime] = None
    status: str = "En marche"
    description: Optional[str] = None
    notes: Optional[str] = None

class EquipmentCreate(EquipmentBase):
    pass

class EquipmentUpdate(BaseModel):
    name: Optional[str] = None
    qr_code: Optional[str] = None
    barcode: Optional[str] = None
    serial_number: Optional[str] = None
    asset_number: Optional[str] = None
    photo_main: Optional[str] = None
    model: Optional[str] = None
    manufacturer: Optional[str] = None
    category_id: Optional[int] = None
    department_id: Optional[int] = None
    location_id: Optional[int] = None
    production_line: Optional[str] = None
    supplier_id: Optional[int] = None
    date_manufactured: Optional[datetime] = None
    date_purchased: Optional[datetime] = None
    date_installed: Optional[datetime] = None
    date_warranty_end: Optional[datetime] = None
    status: Optional[str] = None
    description: Optional[str] = None
    notes: Optional[str] = None

class EquipmentSimple(BaseModel):
    id: int
    equipment_id: str
    name: str
    status: str
    model_config = ConfigDict(from_attributes=True)

class Equipment(EquipmentBase):
    id: int
    category: Optional[Category] = None
    department: Optional[Department] = None
    location: Optional[Location] = None
    supplier: Optional[Supplier] = None
    spare_parts: List[SparePart] = []
    
    model_config = ConfigDict(from_attributes=True)

# Checklist Item Schemas
class ChecklistItemBase(BaseModel):
    description: str
    checked: bool = False
    type: str = "checkbox"
    numeric_value: Optional[float] = None
    numeric_unit: Optional[str] = None
    pass_fail: Optional[str] = None
    comment: Optional[str] = None
    signature_data: Optional[str] = None
    photo_url: Optional[str] = None

class ChecklistItemCreate(ChecklistItemBase):
    pass

class ChecklistItem(ChecklistItemBase):
    id: int
    work_order_id: int
    model_config = ConfigDict(from_attributes=True)

# Photo Schemas
class PhotoBase(BaseModel):
    file_url: str
    description: Optional[str] = None

class Photo(PhotoBase):
    id: int
    work_order_id: int
    uploaded_at: datetime
    model_config = ConfigDict(from_attributes=True)

# WorkOrder Schemas
class WorkOrderBase(BaseModel):
    title: str
    description: Optional[str] = None
    type: str = "Corrective"
    status: str = "Planifiée"
    priority: str = "Moyenne"
    scheduled_date: datetime
    estimated_duration: Optional[float] = None
    actual_duration: Optional[float] = None
    equipment_id: int
    assigned_tech_id: Optional[int] = None

class WorkOrderCreate(WorkOrderBase):
    checklist_items: List[ChecklistItemCreate] = []

class WorkOrderUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    scheduled_date: Optional[datetime] = None
    estimated_duration: Optional[float] = None
    actual_duration: Optional[float] = None
    assigned_tech_id: Optional[int] = None
    closed_at: Optional[datetime] = None

class WorkOrder(WorkOrderBase):
    id: int
    closed_at: Optional[datetime] = None
    equipment: EquipmentSimple
    assigned_tech: Optional[UserBase] = None
    checklist_items: List[ChecklistItem] = []
    photos: List[Photo] = []

    model_config = ConfigDict(from_attributes=True)

# Purchase Order Item Schemas
class PurchaseOrderItemBase(BaseModel):
    spare_part_id: int
    quantity: int
    unit_price: float

class PurchaseOrderItemCreate(PurchaseOrderItemBase):
    pass

class PurchaseOrderItem(PurchaseOrderItemBase):
    id: int
    spare_part: SparePart
    model_config = ConfigDict(from_attributes=True)

# Purchase Order Schemas
class PurchaseOrderBase(BaseModel):
    order_number: str
    supplier_id: int
    status: str = "Besoin"
    total_amount: float = 0.0

class PurchaseOrderCreate(PurchaseOrderBase):
    items: List[PurchaseOrderItemCreate] = []

class PurchaseOrderUpdate(BaseModel):
    status: Optional[str] = None
    delivery_date: Optional[datetime] = None

class PurchaseOrder(PurchaseOrderBase):
    id: int
    order_date: datetime
    delivery_date: Optional[datetime] = None
    supplier: Supplier
    items: List[PurchaseOrderItem] = []
    model_config = ConfigDict(from_attributes=True)

# Maintenance Plan Schemas
class MaintenancePlanBase(BaseModel):
    equipment_id: int
    title: str
    interval_days: int
    last_done: Optional[datetime] = None
    next_due: datetime
    checklist_template: Optional[str] = None

class MaintenancePlanCreate(MaintenancePlanBase):
    pass

class MaintenancePlan(MaintenancePlanBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

# Document Schemas
class DocumentBase(BaseModel):
    name: str
    type: str
    file_url: str

class DocumentCreate(DocumentBase):
    equipment_id: int

class Document(DocumentBase):
    id: int
    equipment_id: int
    uploaded_at: datetime
    model_config = ConfigDict(from_attributes=True)

# Notification Schemas
class Notification(BaseModel):
    id: int
    type: str
    message: str
    is_read: bool
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

# AuditLog Schemas
class AuditLog(BaseModel):
    id: int
    user_id: Optional[int]
    user: Optional[UserBase]
    action: str
    target_type: Optional[str]
    target_id: Optional[int]
    timestamp: datetime
    model_config = ConfigDict(from_attributes=True)

# Dashboard KPI Schema
class DashboardKPIs(BaseModel):
    total_equipments: int
    running_equipments: int
    maintenance_equipments: int
    down_equipments: int
    out_of_service_equipments: int
    open_work_orders: int
    closed_work_orders: int
    total_maintenance_cost: float
    spare_parts_value: float
    low_stock_alerts_count: int
    oee: float
    mtbf_hours: float
    mttr_hours: float
    availability_percent: float
    total_failures: int
    man_hours: float
    energy_kwh: float
    co2_emissions_kg: float
    productivity_index: float
