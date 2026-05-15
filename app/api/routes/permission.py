from fastapi import APIRouter, HTTPException,Depends, status
from pydantic import BaseModel
from typing import List
from sqlmodel import Session
from app.db.session import get_db
from app.services.permission_service import PermissionService
from app.schemas.permission import PermissionCreate, PermissionRead, PermissionUpdate
from app.utils.auth import get_current_user

router = APIRouter(
    prefix="/permissions", 
    tags=["Permissions"], 
    dependencies=[Depends(get_current_user)]
)

@router.post("/", response_model=PermissionRead, status_code=status.HTTP_201_CREATED)
def create_permission(permission: PermissionCreate, db: Session = Depends(get_db)):
    """**Crea un nuevo permiso aplicando reglas de negocio.**
    
    **Reglas:**
    - Un permiso no puede tener el mismo nombre que otro permiso existente.

    **Args:**
    - `permission (PermissionCreate)`: datos del permiso a crear
    - `db (Session, optional)`: sesión de base de datos

    **Returns:**
    - `PermissionRead`: permiso creado

    **Raises:**
    - `HTTPException 400`: si hay conflicto de permiso
    """
    service = PermissionService(db)
    
    try:
        return service.create_permission(permission)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
             
@router.get("/", response_model=List[PermissionRead])
def list_permissions(db: Session = Depends(get_db)):
    """**Retorna todos los permisos registrados.**"""
    service = PermissionService(db)
    return service.list_permissions()

@router.get("/enabled", response_model=List[PermissionRead])
def list_active_permissions(db: Session = Depends(get_db)):
    """**Retorna todos los permisos registrados.**"""
    service = PermissionService(db)
    return service.list_permissions_enabled()

@router.get("/{id}", response_model=PermissionRead)
def get_permission(id: int, db: Session = Depends(get_db)):
    """**Obtiene los detalles de un permiso específico por su ID.**

    **Args:**
    - `id (int)`: ID del permiso
    - `db (Session, optional)`: sesión de base de datos

    **Returns:**
    - `PermissionRead`: detalles del permiso

    **Raises:**
    - `HTTPException 404`: si el permiso no existe
    """
    service = PermissionService(db)
    result = service.get_permission(id)
    if not result:
        raise HTTPException(status_code=404, detail="Permission not found")
    return result

@router.put("/{id}", response_model=PermissionRead)
def update_permission(id: int, permission: PermissionUpdate, db: Session = Depends(get_db)):
    """**Actualiza los detalles de un permiso específico por su ID.**

    **Reglas:**
    - Solo se pueden actualizar permisos existentes.
    - El nombre del permiso debe seguir siendo único.

    **Args:**
    - `id (int)`: ID del permiso a actualizar
    - `permission (PermissionUpdate)`: datos actualizados del permiso
    - `db (Session, optional)`: sesión de base de datos

    **Returns:**
    - `PermissionRead`: permiso actualizado

    **Raises:**
    - `HTTPException 404`: si el permiso no existe
    - `HTTPException 400`: si hay conflicto de nombre
    """
    service = PermissionService(db)
    
    try:
        result = service.update_permission(id, permission)
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Permiso no encontrado"
            )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.patch("/{id}/toggle-status")
def toggle_permission_status(id: int, db: Session = Depends(get_db)):
    """**Alterna el estado activo de un permiso específico por su ID.**

    **Reglas:**
    - No se permite activar un permiso si su rol asociado está inactivo.
    - No se permite desactivar un permiso si tiene roles activos asociados.

    **Args:**
    - `id (int)`: ID del permiso a actualizar
    - `db (Session, optional)`: sesión de base de datos

    **Returns:**
    - `PermissionRead`: permiso actualizado

    **Raises:**
    - `HTTPException 404`: si el permiso no existe
    - `HTTPException 400`: si hay conflicto de estado
    """
    service = PermissionService(db)
    try:
        is_active = service.toggle_permission_status(id)
        return {
            "message": "El estado del PERMISO ha sido actualizado",
            "is_active": is_active
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
@router.delete("/{id}")
def delete_permission(id: int, db: Session = Depends(get_db)):
    """**Elimina un permiso específico por su ID.**

    **Reglas:**
    - No se permite eliminar permisos asociados a roles activos.
    - No se permite eliminar permisos asociados a roles inactivos si el permiso está activo.

    **Args:**
    - `id (int)`: ID del permiso a eliminar
    - `db (Session, optional)`: sesión de base de datos

    **Returns:**
    - `dict`: mensaje de éxito
    """
    service = PermissionService(db)
    try:
        success = service.delete_permission(id)
        if not success:
            raise HTTPException(status_code=404, detail="Permission not found")
        return {"message": "Permission deleted successfully"}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )