import asyncio
import json
import random
from typing import List
from datetime import datetime

from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, status
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from ..core.database import SessionLocal, get_db
from ..core.auth import admin_or_manager, SECRET_KEY, ALGORITHM
from ..core.security import is_session_revoked
from ..models import models
from ..crud import crud
from ..schemas import schemas

router = APIRouter(prefix="/telemetry", tags=["telemetry"])


def _authenticate_ws_token(token: Optional[str], db: Session) -> bool:
    if not token:
        return False
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        session_id = payload.get("sid")
        if not username or is_session_revoked(db, session_id):
            return False
    except JWTError:
        return False
    return db.query(models.User).filter(models.User.username == username).first() is not None

# Global state
telemetry_state = {
    "EQ001_temp": 68.4,
    "EQ001_press": 7.2,
    "EQ002_vib": 1.8,
    "EQ002_rpm": 1450,
    "EQ003_curr": 12.4,
    "EQ003_volt": 24.1,
    "EQ004_oil": 82
}

sensor_status = {
    "EQ001_temp": "OK",
    "EQ002_vib": "OK",
    "EQ003_volt": "OK",
    "EQ004_oil": "OK"
}

# Keep track of triggered alerts to prevent duplicate work order creation
active_alerts = set()

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception:
                pass

manager = ConnectionManager()

def trigger_automated_maintenance(db: Session, equipment_code: str, title: str, sensor_key: str, unit: str):
    active_alerts.add(equipment_code)
    
    # Update equipment status to "En panne"
    equipment = db.query(models.Equipment).filter(models.Equipment.equipment_id == equipment_code).first()
    if not equipment:
        return
    
    equipment.status = "En panne"
    sensor_status[sensor_key] = "ALERT"
    
    # Assign to tech2 (Sophie) by default for simulated IoT work orders
    tech = db.query(models.User).filter(models.User.username == "tech2").first()
    tech_id = tech.id if tech else None
    
    wo_create = schemas.WorkOrderCreate(
        title=f"Alerte IoT Prédictive: {title}",
        description=f"Créé automatiquement suite à un dépassement de seuil critique sur le capteur IoT. Valeur lue: {telemetry_state[sensor_key]} {unit}.",
        type="Urgente",
        status="Planifiée",
        priority="Critique",
        scheduled_date=datetime.utcnow(),
        estimated_duration=1.5,
        equipment_id=equipment.id,
        assigned_tech_id=tech_id,
        checklist_items=[
            schemas.ChecklistItemCreate(description="Sécuriser la machine et la zone", checked=False, type="checkbox"),
            schemas.ChecklistItemCreate(description="Relever manuellement le paramètre critique", checked=False, type="number", numeric_unit=unit),
            schemas.ChecklistItemCreate(description="Remplacer le composant défaillant ou lubrifier", checked=False, type="checkbox"),
            schemas.ChecklistItemCreate(description="Valider le retour au statut normal", checked=False, type="pass_fail"),
            schemas.ChecklistItemCreate(description="Signature de clôture", checked=False, type="signature")
        ]
    )
    
    # Create the work order under a system admin account
    admin_user = db.query(models.User).join(models.Role).filter(models.Role.name == "Admin").first()
    if not admin_user:
        return
    crud.create_work_order(db, wo_create, user_id=admin_user.id)

def check_anomaly_limits():
    db = SessionLocal()
    try:
        # EQ-001 Temp Alert (> 95.0)
        if telemetry_state["EQ001_temp"] > 95.0 and "EQ-001" not in active_alerts:
            trigger_automated_maintenance(db, "EQ-001", "Température critique (Compresseur)", "EQ001_temp", "°C")
        
        # EQ-002 Vib Alert (> 6.0)
        if telemetry_state["EQ002_vib"] > 6.0 and "EQ-002" not in active_alerts:
            trigger_automated_maintenance(db, "EQ-002", "Vibrations anormales (Pompe Centrifuge)", "EQ002_vib", "mm/s")

        # EQ-003 Volt Alert (< 5.0)
        if telemetry_state["EQ003_volt"] < 5.0 and "EQ-003" not in active_alerts:
            trigger_automated_maintenance(db, "EQ-003", "Court-circuit (Robot ABB)", "EQ003_volt", "Vcc")

        # EQ-004 Oil Alert (< 20.0)
        if telemetry_state["EQ004_oil"] < 20.0 and "EQ-004" not in active_alerts:
            trigger_automated_maintenance(db, "EQ-004", "Niveau d'huile bas (Convoyeur principal)", "EQ004_oil", "L")
            
        db.commit()
    except Exception as e:
        print("Error checking anomaly limits:", e)
    finally:
        db.close()

async def telemetry_background_loop():
    while True:
        try:
            # Temperature
            if sensor_status["EQ001_temp"] == "OK":
                offset = (random.random() - 0.5) * 0.4
                telemetry_state["EQ001_temp"] = round(telemetry_state["EQ001_temp"] + offset, 1)
                
            # Vibration
            if sensor_status["EQ002_vib"] == "OK":
                offset = (random.random() - 0.5) * 0.1
                telemetry_state["EQ002_vib"] = round(telemetry_state["EQ002_vib"] + offset, 2)
                
            # Current
            offset = (random.random() - 0.5) * 0.2
            telemetry_state["EQ003_curr"] = round(telemetry_state["EQ003_curr"] + offset, 1)
            
            # Voltage
            if sensor_status["EQ003_volt"] == "OK":
                telemetry_state["EQ003_volt"] = 24.1
                
            # Oil
            if sensor_status["EQ004_oil"] == "OK":
                if random.random() > 0.92:
                    telemetry_state["EQ004_oil"] = max(10, telemetry_state["EQ004_oil"] - 1)
                    
            check_anomaly_limits()
            
            await manager.broadcast(json.dumps({
                "telemetry": telemetry_state,
                "status": sensor_status
            }))
        except Exception as e:
            print("Error in telemetry loop:", e)
        await asyncio.sleep(1.5)

@router.websocket("/ws")
async def websocket_telemetry_endpoint(websocket: WebSocket, token: Optional[str] = None):
    db = SessionLocal()
    try:
        authenticated = _authenticate_ws_token(token, db)
    finally:
        db.close()
    if not authenticated:
        await websocket.close(code=4401)
        return

    await manager.connect(websocket)
    try:
        # Send initial status
        await websocket.send_text(json.dumps({
            "telemetry": telemetry_state,
            "status": sensor_status
        }))
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

@router.post("/trigger")
async def trigger_anomaly(machine_code: str, db: Session = Depends(get_db), current_user: models.User = Depends(admin_or_manager)):
    if machine_code == "EQ-001":
        telemetry_state["EQ001_temp"] = 105.4
    elif machine_code == "EQ-002":
        telemetry_state["EQ002_vib"] = 8.5
    elif machine_code == "EQ-003":
        telemetry_state["EQ003_volt"] = 0.0
    elif machine_code == "EQ-004":
        telemetry_state["EQ004_oil"] = 12

    check_anomaly_limits()

    await manager.broadcast(json.dumps({
        "telemetry": telemetry_state,
        "status": sensor_status
    }))

    return {"message": f"Anomaly triggered for {machine_code}"}

@router.post("/reset")
async def reset_telemetry(db: Session = Depends(get_db), current_user: models.User = Depends(admin_or_manager)):
    active_alerts.clear()
    
    telemetry_state["EQ001_temp"] = 68.4
    telemetry_state["EQ001_press"] = 7.2
    telemetry_state["EQ002_vib"] = 1.8
    telemetry_state["EQ002_rpm"] = 1450
    telemetry_state["EQ003_curr"] = 12.4
    telemetry_state["EQ003_volt"] = 24.1
    telemetry_state["EQ004_oil"] = 82
    
    for key in sensor_status:
        sensor_status[key] = "OK"
        
    for code in ["EQ-001", "EQ-002", "EQ-003", "EQ-004"]:
        eq = db.query(models.Equipment).filter(models.Equipment.equipment_id == code).first()
        if eq and eq.status == "En panne":
            eq.status = "En marche"
            
    db.commit()

    await manager.broadcast(json.dumps({
        "telemetry": telemetry_state,
        "status": sensor_status
    }))

    return {"message": "Telemetry and equipment statuses reset successfully"}
