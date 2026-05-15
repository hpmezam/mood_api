from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from app.db.session import get_db
from app.schemas.supplier_type import (
    SupplierTypeCreate,
    SupplierTypeRead,
    SupplierTypeStatusToggleResponse,
    SupplierTypeUpdate,
)
from app.services.supplier_type_service import SupplierTypeService
from app.utils.auth import get_current_user


router = APIRouter(
    prefix="/supplier-types",
    tags=["Supplier Types"],
    dependencies=[Depends(get_current_user)]
)


@router.post("/", response_model=SupplierTypeRead, status_code=status.HTTP_201_CREATED)
def create_supplier_type(
    supplier_type: SupplierTypeCreate,
    db: Session = Depends(get_db)
):
    """
    Crea un nuevo tipo de proveedor.

    Reglas de negocio:
    - No puede existir otro tipo de proveedor con el mismo nombre.

    Args:
        supplier_type (SupplierTypeCreate): datos del tipo de proveedor.
        db (Session): sesión activa de base de datos.

    Returns:
        SupplierTypeRead: tipo de proveedor creado.

    Raises:
        HTTPException 400: si ya existe un registro con el mismo nombre.
    """
    service = SupplierTypeService(db)
    try:
        return service.create_supplier_type(supplier_type)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/", response_model=List[SupplierTypeRead])
def list_supplier_types(db: Session = Depends(get_db)):
    """
    Obtiene el listado completo de tipos de proveedor.

    Args:
        db (Session): sesión activa de base de datos.

    Returns:
        List[SupplierTypeRead]: listado completo.
    """
    service = SupplierTypeService(db)
    return service.list_all_supplier_types()


@router.get("/enabled", response_model=List[SupplierTypeRead])
def list_active_supplier_types(db: Session = Depends(get_db)):
    """
    Obtiene únicamente los tipos de proveedor activos.

    Args:
        db (Session): sesión activa de base de datos.

    Returns:
        List[SupplierTypeRead]: listado de tipos activos.
    """
    service = SupplierTypeService(db)
    return service.list_active_supplier_types()


@router.get("/{id}", response_model=SupplierTypeRead)
def get_supplier_type(id: int, db: Session = Depends(get_db)):
    """
    Obtiene un tipo de proveedor por su identificador.

    Args:
        id (int): ID del tipo de proveedor.
        db (Session): sesión activa de base de datos.

    Returns:
        SupplierTypeRead: detalle del tipo de proveedor.

    Raises:
        HTTPException 404: si el registro no existe.
    """
    service = SupplierTypeService(db)
    result = service.get_supplier_type(id)

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tipo de proveedor no encontrado."
        )

    return result


@router.put("/{id}", response_model=SupplierTypeRead)
def update_supplier_type(
    id: int,
    supplier_type: SupplierTypeUpdate,
    db: Session = Depends(get_db)
):
    """
    Actualiza parcialmente un tipo de proveedor existente.

    Reglas de negocio:
    - El registro debe existir.
    - Si se modifica el nombre, este debe seguir siendo único.

    Args:
        id (int): ID del tipo de proveedor.
        supplier_type (SupplierTypeUpdate): cambios a aplicar.
        db (Session): sesión activa de base de datos.

    Returns:
        SupplierTypeRead: tipo de proveedor actualizado.

    Raises:
        HTTPException 400: si hay conflicto de nombre o error de negocio.
    """
    service = SupplierTypeService(db)
    try:
        return service.update_supplier_type(id, supplier_type)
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


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_supplier_type(id: int, db: Session = Depends(get_db)):
    """
    Elimina un tipo de proveedor por su identificador.

    Args:
        id (int): ID del tipo de proveedor.
        db (Session): sesión activa de base de datos.

    Returns:
        None

    Raises:
        HTTPException 404: si el registro no existe.
    """
    service = SupplierTypeService(db)
    try:
        service.delete_supplier_type(id)
        return None
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.patch("/{id}/toggle-status", response_model=SupplierTypeStatusToggleResponse)
def toggle_active_status(id: int, db: Session = Depends(get_db)):
    """
    Alterna el estado activo/inactivo de un tipo de proveedor.

    Args:
        id (int): ID del tipo de proveedor.
        db (Session): sesión activa de base de datos.

    Returns:
        SupplierTypeStatusToggleResponse: mensaje de resultado y estado final.

    Raises:
        HTTPException 404: si el registro no existe.
    """
    service = SupplierTypeService(db)
    try:
        is_active = service.toggle_active_status(id)
        return SupplierTypeStatusToggleResponse(
            message="Estado del tipo de proveedor actualizado correctamente.",
            is_active=is_active
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )