from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from ..core.database import get_db
from ..core.auth import get_current_user, admin_or_manager, technician_or_above
from ..schemas import schemas
from ..crud import crud
from ..models import models

router = APIRouter(prefix="/parts", tags=["parts"])

@router.get("/", response_model=List[schemas.SparePart])
def read_spare_parts(
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return crud.get_spare_parts(db, skip=skip, limit=limit)

@router.get("/{part_id}", response_model=schemas.SparePart)
def read_spare_part(
    part_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    part = crud.get_spare_part_by_id(db, part_id)
    if not part:
        raise HTTPException(status_code=404, detail="Pièce de rechange non trouvée")
    return part

@router.post("/", response_model=schemas.SparePart, status_code=status.HTTP_201_CREATED)
def create_spare_part(
    part: schemas.SparePartCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager)
):
    # Check duplicate code
    existing = db.query(models.SparePart).filter(models.SparePart.code == part.code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Code de pièce déjà existant")
        
    db_part = models.SparePart(**part.model_dump())
    db.add(db_part)
    db.commit()
    db.refresh(db_part)
    
    crud.create_audit_log(db, current_user.id, f"Création de la pièce détachée {db_part.code} ({db_part.name})", "SparePart", db_part.id)
    return db_part

@router.put("/{part_id}", response_model=schemas.SparePart)
def update_spare_part(
    part_id: int,
    part_update: schemas.SparePartUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager)
):
    db_part = crud.get_spare_part_by_id(db, part_id)
    if not db_part:
        raise HTTPException(status_code=404, detail="Pièce non trouvée")
        
    for key, val in part_update.model_dump(exclude_unset=True).items():
        setattr(db_part, key, val)
        
    db.commit()
    db.refresh(db_part)
    
    crud.create_audit_log(db, current_user.id, f"Modification de la pièce détachée {db_part.code}", "SparePart", db_part.id)
    return db_part

@router.put("/{part_id}/stock", response_model=schemas.SparePart)
def update_stock(
    part_id: int,
    quantity: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(technician_or_above)
):
    if quantity < 0:
        raise HTTPException(status_code=400, detail="La quantité en stock ne peut pas être négative")
    # Technicians can request spare parts or update stock directly if they pull one for maintenance
    updated = crud.update_spare_part_stock(db, part_id, quantity, user_id=current_user.id)
    if not updated:
        raise HTTPException(status_code=404, detail="Pièce non trouvée")
    return updated

@router.delete("/{part_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_spare_part(
    part_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager)
):
    result = crud.delete_spare_part(db, part_id, user_id=current_user.id)
    if result is None:
        raise HTTPException(status_code=404, detail="Pièce non trouvée")
    if result == "in_use":
        raise HTTPException(status_code=400, detail="Impossible de supprimer : cette pièce est utilisée dans des commandes d'achat")
    return None

@router.post("/{part_id}/request", response_model=schemas.SparePart)
def request_part_use(
    part_id: int,
    use_quantity: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(technician_or_above)
):
    # Simulates pulling a part from stock for work order
    if use_quantity <= 0:
        raise HTTPException(status_code=400, detail="La quantité demandée doit être positive")

    db_part = crud.get_spare_part_by_id(db, part_id)
    if not db_part:
        raise HTTPException(status_code=404, detail="Pièce non trouvée")

    if db_part.quantity < use_quantity:
        raise HTTPException(status_code=400, detail="Stock insuffisant pour cette pièce")
        
    new_qty = db_part.quantity - use_quantity
    return crud.update_spare_part_stock(db, part_id, new_qty, user_id=current_user.id)
