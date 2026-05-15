from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session
from typing import List, Optional
from datetime import date as dt_date

from app.models.user import User
from app.services.purchase_service import PurchaseService
from app.db.session import get_db
from app.schemas.purchase import PurchaseCreate, PurchaseRead, PurchaseListItem,PurchaseSearch
from app.utils.auth import get_current_user

router = APIRouter(
    prefix="/purchases", 
    tags=["purchases"], 
    dependencies=[Depends(get_current_user)]
)

@router.post("/", response_model=PurchaseRead)
def create_purchase(
    purchase_data: PurchaseCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    service = PurchaseService(db)

    try:
        user = current_user["user"]
        context = current_user["context"]

        if context["is_superadmin"]:
            raise HTTPException(
                status_code=403,
                detail="El superadmin no puede registrar compras"
            )

        sucursal = context.get("sucursal")
        if not sucursal or not sucursal.get("id"):
            raise HTTPException(
                status_code=400,
                detail="No se pudo determinar la sucursal desde el contexto del usuario"
            )

        return service.create_purchase(
            purchase_data=purchase_data,
            current_user=user,
            sucursal_id=sucursal["id"],
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
@router.post("/{purchase_id}/receive", response_model=PurchaseRead)
def receive_purchase(
    purchase_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = PurchaseService(db)
    try:
        user = current_user["user"]
        return service.receive_purchase(purchase_id, user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
#Cancelar compra
@router.post("/{purchase_id}/cancel")
def cancel_purchase(
    purchase_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """**Marca una compra como cancelada.**
      **Reglas:**
    - Solo se pueden cancelar compras que estén en estado DRAFT.
    
    **Args:**
    - `purchase_id (int)`: ID de la compra a marcar como cancelada

    **Returns:**
    - `dict`: mensaje de éxito
    **Raises:**
    - `HTTPException 404`: si la compra no existe
    - `HTTPException 400`: si la compra no está en estado DRAFT o hay error al actualizar
    """
    service = PurchaseService(db)
    try:
        user=current_user["user"]
        purchase = service.cancel_purchase(purchase_id, user)
        return {"message": f"Compra {purchase_id} cancelada exitosamente"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
@router.get("/search", response_model=List[PurchaseListItem])
def search_purchases(
    search_params: PurchaseSearch = Depends(),
    sucursal_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    service = PurchaseService(db)
    try:
        context = current_user["context"]
        if context["is_superadmin"]:
            if not sucursal_id:
                raise HTTPException(status_code=400, detail="Debe especificar una sucursal")
        else:
            sucursal_id = context["sucursal"]["id"]

        return service.search_purchases(search_params, sucursal_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/{purchase_id}", response_model=PurchaseRead)
def get_purchase(
    purchase_id: int,
    db: Session = Depends(get_db)
):
    service = PurchaseService(db)
    purchase = service.get_purchase(purchase_id)
    if not purchase:
        raise HTTPException(status_code=404, detail="Purchase not found")
    return purchase
    


@router.get("/", response_model=List[PurchaseListItem])
def list_purchases(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
    sucursal_id: Optional[int] = Query(default=None),
):
    service = PurchaseService(db)
    try:
        context = current_user["context"]
        if not context["is_superadmin"]:
            sucursal_id = context["sucursal"]["id"]

        return service.list_purchases_compact(sucursal_id=sucursal_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{purchase_id}", response_model=PurchaseRead)
def update_purchase(
    purchase_id: int,
    purchase_data: PurchaseCreate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """**Actualiza una compra existente.**
    
    **Args:**
    - `purchase_id (int)`: ID de la compra
    - `purchase_data (PurchaseCreate)`: datos de la compra a actualizar

    **Returns:**
    - `PurchaseRead`: compra actualizada

    **Raises:**
    - `HTTPException 404`: si la compra no existe
    - `HTTPException 400`: si hay conflicto o error al actualizar la compra
    """
    service = PurchaseService(db)
    try:
        user=current_user["user"]
        purchase = service.update_purchase(purchase_id, purchase_data, user) # type: ignore
        if not purchase:
            raise HTTPException(status_code=404, detail="Purchase not found")
        return purchase
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
