from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from app.db.session import get_db
from app.schemas.supplier_supplier_type import (
    SupplierSupplierTypeCreate,
    SupplierSupplierTypeDeleteResponse,
    SupplierSupplierTypeRead,
    SupplierSupplierTypeStatusToggleResponse,
)
from app.services.supplier_supplier_type_service import SupplierSupplierTypeService
from app.utils.auth import get_current_user


router = APIRouter(
    prefix="/supplier-supplier-types",
    tags=["Supplier-Supplier Types"],
    dependencies=[Depends(get_current_user)]
)


@router.post("/", response_model=SupplierSupplierTypeRead, status_code=status.HTTP_201_CREATED)
def create_supplier_supplier_type(
    association: SupplierSupplierTypeCreate,
    db: Session = Depends(get_db)
):
    """
    Crea una asociación entre un proveedor y un tipo de proveedor.

    Reglas de negocio:
    - El proveedor debe existir.
    - El tipo de proveedor debe existir y estar activo.
    - No puede existir una asociación duplicada.

    Args:
        association (SupplierSupplierTypeCreate): datos de la asociación.
        db (Session): sesión activa de base de datos.

    Returns:
        SupplierSupplierTypeRead: asociación creada.

    Raises:
        HTTPException 400: si existe duplicidad o incumple reglas de negocio.
        HTTPException 404: si el proveedor o el tipo no existen.
    """
    service = SupplierSupplierTypeService(db)

    try:
        return service.assign_supplier_type(
            association.supplier_id,
            association.supplier_type_id
        )
    except ValueError as e:
        message = str(e)

        raise HTTPException(
            status_code=(
                status.HTTP_404_NOT_FOUND
                if "no existe" in message.lower()
                else status.HTTP_400_BAD_REQUEST
            ),
            detail=message
        )


@router.get("/", response_model=List[SupplierSupplierTypeRead])
def list_supplier_supplier_types(db: Session = Depends(get_db)):
    """
    Lista todas las asociaciones entre proveedores y tipos de proveedor.

    Args:
        db (Session): sesión activa de base de datos.

    Returns:
        List[SupplierSupplierTypeRead]: listado completo de asociaciones.
    """
    service = SupplierSupplierTypeService(db)
    return service.list_all_associations()


@router.get("/supplier/{supplier_id}", response_model=List[SupplierSupplierTypeRead])
def list_supplier_types_for_supplier(supplier_id: int, db: Session = Depends(get_db)):
    """
    Lista los tipos asociados a un proveedor específico.

    Args:
        supplier_id (int): ID del proveedor.
        db (Session): sesión activa de base de datos.

    Returns:
        List[SupplierSupplierTypeRead]: asociaciones del proveedor.
    """
    service = SupplierSupplierTypeService(db)
    return service.list_supplier_types_for_supplier(supplier_id)


@router.get("/supplier-type/{supplier_type_id}", response_model=List[SupplierSupplierTypeRead])
def list_suppliers_for_supplier_type(supplier_type_id: int, db: Session = Depends(get_db)):
    """
    Lista los proveedores asociados a un tipo de proveedor específico.

    Args:
        supplier_type_id (int): ID del tipo de proveedor.
        db (Session): sesión activa de base de datos.

    Returns:
        List[SupplierSupplierTypeRead]: asociaciones del tipo.
    """
    service = SupplierSupplierTypeService(db)
    return service.list_suppliers_for_supplier_type(supplier_type_id)


@router.patch("/{id}/toggle-status", response_model=SupplierSupplierTypeStatusToggleResponse)
def toggle_active_status(id: int, db: Session = Depends(get_db)):
    """
    Alterna el estado activo/inactivo de una asociación proveedor-tipo.

    Args:
        id (int): ID de la asociación.
        db (Session): sesión activa de base de datos.

    Returns:
        SupplierSupplierTypeStatusToggleResponse: mensaje de resultado y estado final.

    Raises:
        HTTPException 404: si la asociación no existe.
    """
    service = SupplierSupplierTypeService(db)

    try:
        is_active = service.toggle_active_status(id)
        return SupplierSupplierTypeStatusToggleResponse(
            message="Estado de la asociación actualizado correctamente.",
            is_active=is_active
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.delete("/{id}", response_model=SupplierSupplierTypeDeleteResponse, status_code=status.HTTP_200_OK)
def delete_supplier_supplier_type(id: int, db: Session = Depends(get_db)):
    """
    Elimina una asociación entre proveedor y tipo de proveedor.

    Args:
        id (int): ID de la asociación.
        db (Session): sesión activa de base de datos.

    Returns:
        SupplierSupplierTypeDeleteResponse: mensaje de confirmación.

    Raises:
        HTTPException 404: si la asociación no existe.
    """
    service = SupplierSupplierTypeService(db)

    try:
        return service.remove_supplier_type(id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )