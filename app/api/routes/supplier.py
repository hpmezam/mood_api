from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from app.db.session import get_db
from app.schemas.supplier import (
    SupplierCreate,
    SupplierDeleteResponse,
    SupplierRead,
    SupplierStatusToggleResponse,
    SupplierUpdate,
)
from app.services.supplier_service import SupplierService
from app.utils.auth import get_current_user


router = APIRouter(
    prefix="/suppliers",
    tags=["Suppliers"],
    dependencies=[Depends(get_current_user)]
)


def build_supplier_read(supplier) -> SupplierRead:
    supplier_types = [
        assoc.supplier_type
        for assoc in supplier.supplier_types_assoc
        if assoc.is_active and assoc.supplier_type
    ]

    return SupplierRead(
        id=supplier.id,
        person=supplier.person,
        company=supplier.company,
        supplier_code=supplier.supplier_code,
        is_company=supplier.is_company,
        is_active=supplier.is_active,
        created_at=supplier.created_at,
        supplier_types=supplier_types,
    )


@router.post("/", response_model=SupplierRead, status_code=status.HTTP_201_CREATED)
def create_supplier(
    supplier_data: SupplierCreate,
    db: Session = Depends(get_db)
):
    """
    Crea un nuevo proveedor.

    Reglas de negocio:
    - El proveedor puede estar asociado a una persona o a una empresa, pero no a ambas.
    - La persona o empresa asociada debe existir y estar activa.
    - No puede existir otro proveedor con la misma persona o empresa.
    - Los tipos de proveedor enviados deben existir y estar activos.

    Args:
        supplier_data (SupplierCreate): datos del proveedor.
        db (Session): sesión activa de base de datos.

    Returns:
        SupplierRead: proveedor creado.

    Raises:
        HTTPException 400: si hay conflicto o error de negocio.
    """
    service = SupplierService(db)

    try:
        supplier = service.create_supplier(supplier_data)
        return build_supplier_read(supplier)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/", response_model=List[SupplierRead])
def list_suppliers(db: Session = Depends(get_db)):
    """
    Obtiene una lista de todos los proveedores.

    Args:
        db (Session): sesión activa de base de datos.

    Returns:
        List[SupplierRead]: listado completo de proveedores.
    """
    service = SupplierService(db)
    suppliers = service.list_all_suppliers()
    return [build_supplier_read(supplier) for supplier in suppliers]


@router.get("/enabled", response_model=List[SupplierRead])
def list_active_suppliers(db: Session = Depends(get_db)):
    """
    Obtiene una lista de proveedores activos.

    Args:
        db (Session): sesión activa de base de datos.

    Returns:
        List[SupplierRead]: listado de proveedores activos.
    """
    service = SupplierService(db)
    suppliers = service.list_active_suppliers()
    return [build_supplier_read(supplier) for supplier in suppliers]


@router.get("/{supplier_id}", response_model=SupplierRead)
def get_supplier(supplier_id: int, db: Session = Depends(get_db)):
    """
    Obtiene los detalles de un proveedor por su identificador.

    Args:
        supplier_id (int): ID del proveedor.
        db (Session): sesión activa de base de datos.

    Returns:
        SupplierRead: detalle del proveedor.

    Raises:
        HTTPException 404: si el proveedor no existe.
    """
    service = SupplierService(db)
    supplier = service.get_supplier(supplier_id)

    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proveedor no encontrado."
        )

    return build_supplier_read(supplier)


@router.put("/{supplier_id}", response_model=SupplierRead)
def update_supplier(
    supplier_id: int,
    supplier_data: SupplierUpdate,
    db: Session = Depends(get_db)
):
    """
    Actualiza un proveedor existente.

    Reglas de negocio:
    - El proveedor debe existir.
    - Si se modifica persona o empresa, deben existir, estar activas y no pertenecer a otro proveedor.
    - Si se envían tipos de proveedor, estos reemplazan las asociaciones actuales.

    Args:
        supplier_id (int): ID del proveedor.
        supplier_data (SupplierUpdate): cambios a aplicar.
        db (Session): sesión activa de base de datos.

    Returns:
        SupplierRead: proveedor actualizado.

    Raises:
        HTTPException 404: si el proveedor no existe.
        HTTPException 400: si ocurre un error de negocio.
    """
    service = SupplierService(db)

    try:
        supplier = service.update_supplier(supplier_id, supplier_data)
        if not supplier:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Proveedor no encontrado."
            )
        return build_supplier_read(supplier)
    except ValueError as e:
        message = str(e)
        raise HTTPException(
            status_code=(
                status.HTTP_404_NOT_FOUND
                if message == "El proveedor no existe."
                else status.HTTP_400_BAD_REQUEST
            ),
            detail=message
        )


@router.patch("/{supplier_id}/toggle-status", response_model=SupplierStatusToggleResponse)
def toggle_supplier_active_status(
    supplier_id: int,
    db: Session = Depends(get_db)
):
    """
    Alterna el estado activo/inactivo de un proveedor.

    Args:
        supplier_id (int): ID del proveedor.
        db (Session): sesión activa de base de datos.

    Returns:
        SupplierStatusToggleResponse: mensaje y estado final.

    Raises:
        HTTPException 404: si el proveedor no existe.
    """
    service = SupplierService(db)

    try:
        is_active = service.toggle_active_status(supplier_id)
        return SupplierStatusToggleResponse(
            message="Estado del proveedor actualizado correctamente.",
            is_active=is_active
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.delete("/{supplier_id}", response_model=SupplierDeleteResponse, status_code=status.HTTP_200_OK)
def delete_supplier(
    supplier_id: int,
    db: Session = Depends(get_db)
):
    """
    Elimina un proveedor por su identificador.

    Args:
        supplier_id (int): ID del proveedor.
        db (Session): sesión activa de base de datos.

    Returns:
        SupplierDeleteResponse: mensaje de confirmación.

    Raises:
        HTTPException 404: si el proveedor no existe.
        HTTPException 400: si el proveedor no puede eliminarse por reglas de negocio.
    """
    service = SupplierService(db)

    try:
        return service.delete_supplier(supplier_id)
    except ValueError as e:
        message = str(e)
        raise HTTPException(
            status_code=(
                status.HTTP_404_NOT_FOUND
                if message == "El proveedor no existe."
                else status.HTTP_400_BAD_REQUEST
            ),
            detail=message
        )