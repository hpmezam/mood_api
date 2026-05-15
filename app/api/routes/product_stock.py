from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from app.db.session import get_db
from app.services.product_stock_service import ProductStockService
from app.schemas.product_stock import (
    ProductStockRead,
    ProductStockListResponse,
    ProductStockConfigUpdate
)
from app.utils.auth import get_current_user

router = APIRouter(
    prefix="/product-stocks",
    tags=["Product Stocks"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/", response_model=ProductStockListResponse)
def list_product_stocks(
    sucursal_id: Optional[int] = Query(default=None),
    search: Optional[str] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=500),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Lista el stock actual de productos por sucursal.

    Reglas:
    - Usuario normal: usa su sucursal del contexto.
    - Superadmin: debe enviar `sucursal_id`.
    """
    context = current_user["context"]

    if context["is_superadmin"]:
        if not sucursal_id:
            raise HTTPException(status_code=400, detail="Debe especificar una sucursal")
    else:
        sucursal_id = context["sucursal"]["id"]

    service = ProductStockService(db)
    return service.list_table_by_sucursal(
        sucursal_id=sucursal_id,        # type: ignore
        search=search,
        skip=skip,
        limit=limit,
    )


@router.get("/{stock_id}", response_model=ProductStockRead)
def get_product_stock(
    stock_id: int,
    db: Session = Depends(get_db),
):
    """
    Obtiene un registro de stock por ID.
    """
    service = ProductStockService(db)
    return service.get_stock(stock_id)


@router.get("/by-product/{product_id}", response_model=ProductStockRead)
def get_product_stock_by_product(
    product_id: int,
    sucursal_id: Optional[int] = Query(default=None),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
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

    service = ProductStockService(db)
    return service.get_by_sucursal_and_product(
        sucursal_id=sucursal_id,        # type: ignore
        product_id=product_id,
    )
    
@router.patch("/{stock_id}/config")
def update_product_stock_config(
    stock_id: int,
    data: ProductStockConfigUpdate,
    db: Session = Depends(get_db)
):
    service = ProductStockService(db)
    return service.update_config(stock_id, data)