from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from sqlmodel import Session
from datetime import datetime
from app.db.session import get_db
from app.services.stock_movement_service import StockMovementService
from app.schemas.stock_movement import (
    StockMovementAdjustmentInput,
    StockMovementRead,
    StockMovementInput,
    StockMovementListResponse
)
from app.utils.auth import get_current_user

router = APIRouter(
    prefix="/stock-movements",
    tags=["Stock Movements"],
    dependencies=[Depends(get_current_user)]
)


@router.get("/", response_model=StockMovementListResponse)
def list_stock_movements(
    sucursal_id: Optional[int] = None,
    search: Optional[str] = None,
    movement_type: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    skip: int = 0,
    limit: int = 50,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retorna movimientos de stock para tabla paginada.
    """
    context = current_user["context"]

    if context["is_superadmin"]:
        # puede ver varias o una específica
        pass
    else:
        sucursal_id = context["sucursal"]["id"]

    service = StockMovementService(db)
    return service.list_table(
        sucursal_id=sucursal_id,
        search=search,
        movement_type=movement_type,
        start_date=start_date,
        end_date=end_date,
        skip=skip,
        limit=limit,
    )


@router.post("/register-product-purchase/", response_model=StockMovementRead)
def register_product_purchase(
    stock_movement: StockMovementInput,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Registra una entrada de stock por compra.
    """
    service = StockMovementService(db)
    user_id = current_user["user"].id
    sucursal_id = current_user["context"]["sucursal"]["id"]

    try:
        return service.register_product_purchase(
            sucursal_id=sucursal_id,
            product_id=stock_movement.product_id,
            quantity_base=stock_movement.quantity_base,
            user_id=user_id,
            purchase_id=None,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/register-sale/", response_model=StockMovementRead)
def register_sale(
    stock_movement: StockMovementInput,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Registra una salida de stock por venta.
    """
    service = StockMovementService(db)
    user_id = current_user["user"].id
    sucursal_id = current_user["context"]["sucursal"]["id"]

    try:
        return service.register_sale(
            sucursal_id=sucursal_id,
            product_id=stock_movement.product_id,
            quantity_base=stock_movement.quantity_base,
            user_id=user_id,
            sale_id=0,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/register-internal-use/", response_model=StockMovementRead)
def register_internal_use(
    stock_movement: StockMovementInput,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Registra una salida de stock por uso interno.
    """
    service = StockMovementService(db)
    user_id = current_user["user"].id
    sucursal_id = current_user["context"]["sucursal"]["id"]

    try:
        return service.register_internal_use(
            sucursal_id=sucursal_id,
            product_id=stock_movement.product_id,
            quantity_base=stock_movement.quantity_base,
            user_id=user_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/register-gift/", response_model=StockMovementRead)
def register_gift(
    stock_movement: StockMovementInput,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Registra una salida de stock por regalo.
    """
    service = StockMovementService(db)
    user_id = current_user["user"].id
    sucursal_id = current_user["context"]["sucursal"]["id"]

    try:
        return service.register_gift(
            sucursal_id=sucursal_id,
            product_id=stock_movement.product_id,
            quantity_base=stock_movement.quantity_base,
            user_id=user_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/register-waste/", response_model=StockMovementRead)
def register_waste(
    stock_movement: StockMovementInput,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Registra una salida de stock por merma.
    """
    service = StockMovementService(db)
    user_id = current_user["user"].id
    sucursal_id = current_user["context"]["sucursal"]["id"]

    try:
        return service.register_waste(
            sucursal_id=sucursal_id,
            product_id=stock_movement.product_id,
            quantity_base=stock_movement.quantity_base,
            user_id=user_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/register-adjustment/", response_model=StockMovementRead)
def register_adjustment(
    stock_movement: StockMovementAdjustmentInput,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Registra un ajuste manual de stock.
    """
    service = StockMovementService(db)
    user_id = current_user["user"].id
    sucursal_id = current_user["context"]["sucursal"]["id"]

    try:
        return service.register_adjustment(
            sucursal_id=sucursal_id,
            product_id=stock_movement.product_id,
            quantity_base=stock_movement.quantity_base,
            user_id=user_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{stock_movement_id}", response_model=StockMovementRead)
def get_stock_movement(
    stock_movement_id: int,
    db: Session = Depends(get_db)
):
    """
    Obtiene un movimiento de stock por su ID.
    """
    service = StockMovementService(db)
    movement = service.get_movement(stock_movement_id)

    if not movement:
        raise HTTPException(status_code=404, detail="Stock movement not found")

    return movement


@router.get("/all/", response_model=List[StockMovementRead])
def get_all_stock_movements(db: Session = Depends(get_db)):
    """
    Obtiene todos los movimientos de stock.
    """
    service = StockMovementService(db)
    return service.list_all()


@router.get("/current-stock/", response_model=float)
def get_current_stock(
    product_id: int,
    sucursal_id: int | None = None,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Obtiene el stock actual de un producto en una sucursal.
    """
    context = current_user["context"]

    if context["is_superadmin"]:
        if not sucursal_id:
            raise HTTPException(status_code=400, detail="Debe especificar una sucursal")
    else:
        sucursal_id = context["sucursal"]["id"]

    service = StockMovementService(db)
    return float(service.get_current_stock(sucursal_id, product_id))    # type: ignore


@router.get("/history/by-product/", response_model=List[StockMovementRead])
def get_movement_history_by_product(
    product_id: int,
    sucursal_id: int | None = None,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Obtiene el historial de movimientos de un producto por sucursal.
    """
    context = current_user["context"]

    if context["is_superadmin"]:
        if not sucursal_id:
            raise HTTPException(status_code=400, detail="Debe especificar una sucursal")
    else:
        sucursal_id = context["sucursal"]["id"]

    service = StockMovementService(db)
    return service.get_movement_history(sucursal_id=sucursal_id, product_id=product_id) # type: ignore