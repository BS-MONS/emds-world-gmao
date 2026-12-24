from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from ..core.database import get_db
from ..core.auth import admin_or_manager
from ..schemas import schemas
from ..crud import crud
from ..models import models

router = APIRouter(prefix="/suppliers", tags=["suppliers"])

@router.get("/", response_model=List[schemas.Supplier])
def read_suppliers(
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager)
):
    return crud.get_suppliers(db, skip=skip, limit=limit)


@router.get("/overview/all")
def read_supplier_overview(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    result = []
    for supplier in db.query(models.Supplier).all():
        orders = sorted(supplier.purchase_orders, key=lambda order: order.order_date, reverse=True)
        result.append({
            "id": supplier.id,
            "name": supplier.name,
            "address": supplier.address,
            "contact_name": supplier.contact_name,
            "email": supplier.email,
            "phone": supplier.phone,
            "website": supplier.website,
            "delivery_time": supplier.delivery_time,
            "rating": supplier.rating,
            "orders_count": len(orders),
            "total_spent": sum(order.total_amount or 0 for order in orders),
            "last_purchase": orders[0].order_date if orders else None,
        })
    return result


# Declared before /{sup_id} so the static route is never captured as an ID.
@router.get("/purchase-orders/all", response_model=List[schemas.PurchaseOrder])
def read_all_purchase_orders(
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    return crud.get_purchase_orders(db, skip=skip, limit=limit)

@router.get("/{sup_id}", response_model=schemas.Supplier)
def read_supplier(
    sup_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager)
):
    supplier = crud.get_supplier_by_id(db, sup_id)
    if not supplier:
        raise HTTPException(status_code=404, detail="Fournisseur non trouvé")
    return supplier

@router.post("/", response_model=schemas.Supplier, status_code=status.HTTP_201_CREATED)
def create_supplier(
    supplier: schemas.SupplierCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager)
):
    db_sup = models.Supplier(**supplier.model_dump())
    db.add(db_sup)
    db.commit()
    db.refresh(db_sup)
    crud.create_audit_log(db, current_user.id, f"Création du fournisseur {db_sup.name}", "Supplier", db_sup.id)
    return db_sup


@router.put("/{sup_id}", response_model=schemas.Supplier)
def update_supplier(
    sup_id: int,
    supplier: schemas.SupplierUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager)
):
    updated = crud.update_supplier(db, sup_id, supplier, user_id=current_user.id)
    if not updated:
        raise HTTPException(status_code=404, detail="Fournisseur non trouvé")
    return updated

# Purchase Orders management
@router.get("/purchase-orders/list", response_model=List[schemas.PurchaseOrder])
def read_purchase_orders(
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager)
):
    return crud.get_purchase_orders(db, skip=skip, limit=limit)

@router.put("/purchase-orders/{po_id}/status", response_model=schemas.PurchaseOrder)
def update_po_status(
    po_id: int,
    status: str, # Besoin, Approbation, Commandé, Livré, Installé
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager)
):
    # Verify valid state transitions
    db_po = crud.get_purchase_order_by_id(db, po_id)
    if not db_po:
        raise HTTPException(status_code=404, detail="Bon de commande non trouvé")
        
    updated = crud.update_purchase_order_status(db, po_id, status, user_id=current_user.id)
    return updated

@router.post("/purchase-orders/create-manual", response_model=schemas.PurchaseOrder)
def create_manual_purchase_order(
    supplier_id: int,
    part_id: int,
    quantity: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager)
):
    part = crud.get_spare_part_by_id(db, part_id)
    if not part:
        raise HTTPException(status_code=404, detail="Pièce non trouvée")
        
    order_num = f"BC-{datetime.utcnow().strftime('%Y%m%d')}-M{part.id}"
    
    po = models.PurchaseOrder(
        order_number=order_num,
        supplier_id=supplier_id,
        status="Besoin",
        total_amount=quantity * part.price
    )
    db.add(po)
    db.commit()
    db.refresh(po)
    
    po_item = models.PurchaseOrderItem(
        purchase_order_id=po.id,
        spare_part_id=part_id,
        quantity=quantity,
        unit_price=part.price
    )
    db.add(po_item)
    db.commit()
    db.refresh(po)
    
    crud.create_audit_log(db, current_user.id, f"Création manuelle Bon de Commande {order_num}", "PurchaseOrder", po.id)
    return po
