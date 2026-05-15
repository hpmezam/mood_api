from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from app.db.session import get_db
from app.schemas.supplier_product_presentation import (
    SupplierProductPresentationCreate,
    SupplierProductPresentationRead,
    SupplierProductPresentationUpdate,
    SupplierProductPresentationListItem,
    SupplierProductPresentationOption,
)
from app.services.supplier_product_presentation_service import (
    SupplierProductPresentationService,
)
from app.utils.auth import get_current_user


router = APIRouter(
    prefix="/supplier-product-presentations",
    tags=["supplier-product-presentations"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/", response_model=SupplierProductPresentationRead)
def create_supplier_product_presentation(
    data: SupplierProductPresentationCreate,
    db: Session = Depends(get_db),
):
    """
    Crea una asociación entre un proveedor y una presentación de producto.
    """
    service = SupplierProductPresentationService(db)
    try:
        return service.create(data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=List[SupplierProductPresentationListItem])
def list_supplier_product_presentations(
    supplier_id: Optional[int] = Query(default=None),
    only_active: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    """
    Lista asociaciones proveedor-presentación.
    Si se envía supplier_id, filtra por proveedor.
    """
    service = SupplierProductPresentationService(db)
    try:
        if supplier_id is not None:
            return service.list_by_supplier(supplier_id=supplier_id, only_active=only_active)
        return service.list_all()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{spp_id}", response_model=SupplierProductPresentationRead)
def get_supplier_product_presentation(
    spp_id: int,
    db: Session = Depends(get_db),
):
    """
    Obtiene el detalle de una asociación proveedor-presentación.
    """
    service = SupplierProductPresentationService(db)
    obj = service.get(spp_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Registro no encontrado")
    return obj


@router.put("/{spp_id}", response_model=SupplierProductPresentationRead)
def update_supplier_product_presentation(
    spp_id: int,
    data: SupplierProductPresentationUpdate,
    db: Session = Depends(get_db),
):
    """
    Actualiza una asociación proveedor-presentación.
    """
    service = SupplierProductPresentationService(db)
    try:
        return service.update(spp_id, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/{spp_id}/deactivate", response_model=SupplierProductPresentationRead)
def deactivate_supplier_product_presentation(
    spp_id: int,
    db: Session = Depends(get_db),
):
    """
    Desactiva una asociación proveedor-presentación.
    """
    service = SupplierProductPresentationService(db)
    try:
        return service.deactivate(spp_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/{spp_id}/activate", response_model=SupplierProductPresentationRead)
def activate_supplier_product_presentation(
    spp_id: int,
    db: Session = Depends(get_db),
):
    """
    Activa una asociación proveedor-presentación.
    """
    service = SupplierProductPresentationService(db)
    try:
        return service.activate(spp_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/supplier/{supplier_id}/options",
    response_model=List[SupplierProductPresentationOption]
)
def list_purchase_options_by_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
):
    """
    Devuelve opciones rápidas de compra para un proveedor.
    Pensado para selects/autocompletes en el módulo de compras.
    """
    service = SupplierProductPresentationService(db)
    try:
        return service.list_purchase_options_by_supplier(supplier_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
@router.delete("/{spp_id}")
def delete_supplier_product_presentation(
    spp_id: int,
    db: Session = Depends(get_db),
):
    """
    Elimina una asociación proveedor-presentación.

    Reglas:
    - Debe existir.
    - No se puede eliminar si tiene componentes asociados.
    """
    service = SupplierProductPresentationService(db)
    try:
        return service.delete(spp_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))