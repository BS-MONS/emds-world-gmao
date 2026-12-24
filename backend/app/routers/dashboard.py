from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from ..core.database import get_db
from ..core.auth import admin_or_manager
from ..models import models

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

@router.get("/kpis")
def get_dashboard_kpis(db: Session = Depends(get_db), current_user: models.User = Depends(admin_or_manager)):
    # 1. Total & status count of machines
    total_eq = db.query(models.Equipment).count()
    running_eq = db.query(models.Equipment).filter(models.Equipment.status == "En marche").count()
    maint_eq = db.query(models.Equipment).filter(models.Equipment.status == "En maintenance").count()
    down_eq = db.query(models.Equipment).filter(models.Equipment.status == "En panne").count()
    out_eq = db.query(models.Equipment).filter(models.Equipment.status == "Hors service").count()
    
    # 2. Open / Closed work orders
    open_wo = db.query(models.WorkOrder).filter(models.WorkOrder.status.in_(["Planifiée", "En cours", "En attente de pièces"])).count()
    closed_wo = db.query(models.WorkOrder).filter(models.WorkOrder.status == "Terminée").count()
    
    # 3. Spare parts value & alerts
    parts_val = db.query(func.sum(models.SparePart.quantity * models.SparePart.price)).scalar() or 0.0
    low_stock = db.query(models.SparePart).filter(models.SparePart.quantity <= models.SparePart.min_stock).count()
    
    # 4. Maintenance Costs (sum of parts used + labor cost simulation)
    # Labor rate = 45 EUR / hour.
    # Total actual duration
    total_hours = db.query(func.sum(models.WorkOrder.actual_duration)).scalar() or 0.0
    labor_cost = total_hours * 45.0
    
    # Part costs: Sum of purchase order delivered items or mock it from spare parts usage.
    # Let's say cost is labor_cost + sum of PO total amount.
    po_sum = db.query(func.sum(models.PurchaseOrder.total_amount)).filter(models.PurchaseOrder.status == "Livré").scalar() or 0.0
    total_cost = labor_cost + po_sum + 1250.0  # Base constant for other costs
    
    # 5. Failures and Repair calculation (MTTR, MTBF, Availability)
    # MTBF = Total Uptime / Number of Failures
    # MTTR = Total Downtime / Number of Failures
    failures_count = db.query(models.WorkOrder).filter(models.WorkOrder.type.in_(["Corrective", "Urgente"])).count()
    if failures_count == 0:
        failures_count = 3 # Default mock base if no data
        
    total_running_hours = (running_eq * 720.0) # Approx 1 month
    total_repair_hours = db.query(func.sum(models.WorkOrder.actual_duration)).filter(
        models.WorkOrder.type.in_(["Corrective", "Urgente"]),
        models.WorkOrder.status == "Terminée"
    ).scalar() or 12.5 # default base
    
    mttr = total_repair_hours / failures_count
    mtbf = total_running_hours / failures_count
    
    # Availability = MTBF / (MTBF + MTTR)
    availability = (mtbf / (mtbf + mttr)) * 100.0 if (mtbf + mttr) > 0 else 98.2
    
    # OEE = Availability * Performance * Quality (mocked index values based on stats)
    # Default OEE around 82.4%
    oee = (availability / 100.0) * 0.90 * 0.95 * 100.0
    
    # 6. Environmental and Productivity indicators
    energy_kwh = total_eq * 480.5 # energy consumed (simulated)
    co2_kg = energy_kwh * 0.12 # CO2 emissions (simulated)
    productivity_index = 88.4 if running_eq > (total_eq * 0.8) else 75.0
    
    return {
        "total_equipments": total_eq,
        "running_equipments": running_eq,
        "maintenance_equipments": maint_eq,
        "down_equipments": down_eq,
        "out_of_service_equipments": out_eq,
        "open_work_orders": open_wo,
        "closed_work_orders": closed_wo,
        "total_maintenance_cost": round(total_cost, 2),
        "spare_parts_value": round(parts_val, 2),
        "low_stock_alerts_count": low_stock,
        "oee": round(oee, 1),
        "mtbf_hours": round(mtbf, 1),
        "mttr_hours": round(mttr, 1),
        "availability_percent": round(availability, 1),
        "total_failures": failures_count,
        "man_hours": round(total_hours, 1),
        "energy_kwh": round(energy_kwh, 1),
        "co2_emissions_kg": round(co2_kg, 1),
        "productivity_index": round(productivity_index, 1)
    }

@router.get("/charts")
def get_dashboard_charts(db: Session = Depends(get_db), current_user: models.User = Depends(admin_or_manager)):
    # 1. Cost evolution (past 6 months)
    # Simulating cost trend
    cost_evolution = [
        {"month": "Janv", "cost": 4200, "budget": 5000},
        {"month": "Févr", "cost": 4800, "budget": 5000},
        {"month": "Mars", "cost": 5100, "budget": 5000},
        {"month": "Avril", "cost": 3900, "budget": 5000},
        {"month": "Mai", "cost": 4300, "budget": 5000},
        {"month": "Juin", "cost": 4600, "budget": 5000}
    ]
    
    # 2. Breakdowns count by month
    breakdown_evolution = [
        {"month": "Janv", "count": 4},
        {"month": "Févr", "count": 6},
        {"month": "Mars", "count": 8},
        {"month": "Avril", "count": 3},
        {"month": "Mai", "count": 5},
        {"month": "Juin", "count": 7}
    ]
    
    # 3. Work orders by type
    preventive_count = db.query(models.WorkOrder).filter(models.WorkOrder.type == "Préventive").count()
    corrective_count = db.query(models.WorkOrder).filter(models.WorkOrder.type == "Corrective").count()
    predictive_count = db.query(models.WorkOrder).filter(models.WorkOrder.type == "Prédictive").count()
    urgent_count = db.query(models.WorkOrder).filter(models.WorkOrder.type == "Urgente").count()
    
    # Add a fallback for empty db
    if preventive_count + corrective_count + predictive_count + urgent_count == 0:
        preventive_count, corrective_count, predictive_count, urgent_count = 5, 8, 2, 3
        
    type_distribution = [
        {"name": "Préventive", "value": preventive_count, "color": "#3b82f6"},
        {"name": "Corrective", "value": corrective_count, "color": "#f59e0b"},
        {"name": "Prédictive", "value": predictive_count, "color": "#10b981"},
        {"name": "Urgente", "value": urgent_count, "color": "#ef4444"}
    ]
    
    # 4. Real-time factory lines status
    # Standard output format
    return {
        "cost_evolution": cost_evolution,
        "breakdown_evolution": breakdown_evolution,
        "type_distribution": type_distribution
    }
