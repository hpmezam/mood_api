from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel  
from typing import List
from sqlmodel import Session
from app.db.session import get_db
from app.services.sucursal_service import SucursalService
from app.services.user_sucursal_role_service import UserSucursalRoleService
from app.services.user_sucursal_service import UserSucursalService
from app.core.permission import require_superadmin
from app.schemas.sucursal import (
    SucursalCreate, 
    SucursalRead, 
    SucursalUpdate, 
    UserSucursalRead,
    RoleSucursalRead,
    UserSucursalReadWithRoles
)
from app.utils.auth import get_current_user

router = APIRouter(
    prefix="/sucursales",
    tags=["Sucursales"],
    dependencies=[Depends(get_current_user)]
)

# ----------------------------
# Endpoint para crear una sucursal
# ----------------------------
@router.post("/", response_model=SucursalRead)
def create_sucursal(
    sucursal: SucursalCreate,
    db: Session = Depends(get_db),
    current_user = Depends(require_superadmin)
):
    """
    **Crea una nueva sucursal aplicando reglas de negocio.**
    
    **Reglas:**
    - Solo los superadministradores pueden crear sucursales.

    **Args:**
       - `sucursal (SucursalCreate)`: datos de la sucursal a crear
       - `db (Session, optional)`: sesión de base de datos
       - `current_user`: usuario actual

    **Returns:**
    - `SucursalRead`: sucursal creada
    """
    service = SucursalService(db)
    return service.create(sucursal)
# ----------------------------
# Endpoint que retorna una lista de sucursales
# ----------------------------
@router.get("/", response_model=List[SucursalRead])
def list_sucursales(db: Session = Depends(get_db)):
    """**Retorna todas las sucursales registradas.**

    **Uso:**
    - Para visualizar todas las sucursales existentes, independientemente de su estado o asignaciones
    """
    service = SucursalService(db)
    return service.list_sucursales()

@router.get("/me", response_model=SucursalRead)
def get_my_sucursal(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    context = current_user["context"]

    if context["is_superadmin"]:
        raise HTTPException(403, "Superadmin no tiene sucursal directa")

    sucursal_id = context["sucursal"]["id"]

    service = SucursalService(db)
    return service.get_sucursal(sucursal_id)

@router.put("/me")
def update_my_sucursal(
    payload: SucursalUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    context = current_user["context"]

    if context["is_superadmin"]:
        raise HTTPException(403, "Superadmin no tiene sucursal directa")
    
    sucursal_id = context["sucursal"]["id"]
    service = SucursalService(db)
    return service.update_sucursal(sucursal_id, payload)


# ----------------------------
#Retornar sucursales activas
@router.get("/enabled/", response_model=List[SucursalRead])
def list_active_sucursales(db: Session = Depends(get_db)):
    """**Retorna todas las sucursales activas.**

    **Uso:**
    - Para visualizar todas las sucursales activas existentes.
    """
    service = SucursalService(db)
    return service.list_active_sucursales()

# ----------------------------
@router.get("/users/enabled", response_model=list[UserSucursalReadWithRoles])
def get_active_users(
    current=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    '''**Obtiene los usuarios activos asociados a la sucursal del usuario autenticado.**
    **Reglas:**
    - Si el usuario es superadmin, se retornan los usuarios activos de todas las sucursales.
    - Si el usuario no es superadmin, se retornan solo los usuarios activos de su propia sucursal.
    '''
    service = UserSucursalService(db)
    is_admin = current["context"]["is_superadmin"]
    sucursal_id = None if is_admin else current["context"]["sucursal"]["id"]

    return service.get_users(sucursal_id=sucursal_id, is_admin=is_admin, is_active=True)


@router.get("/users", response_model=list[UserSucursalReadWithRoles])
def get_all_users(
    current=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    '''**Obtiene todos los usuarios asociados a la sucursal del usuario autenticado, independientemente de su estado.**
    **Reglas:**
    - Si el usuario es superadmin, se retornan todos los usuarios de todas las sucursales.
    - Si el usuario no es superadmin, se retornan solo los usuarios de su propia sucursal.
    '''
    service = UserSucursalService(db)
    is_admin = current["context"]["is_superadmin"]
    sucursal_id = None if is_admin else current["context"]["sucursal"]["id"]

    return service.get_users(sucursal_id=sucursal_id, is_admin=is_admin, is_active=None)
@router.get("/roles", response_model=list[RoleSucursalRead])
def get_roles_by_branch(
    current = Depends(get_current_user),
    db: Session = Depends(get_db) 
):
    """**Obtiene los roles asociados a la sucursal del usuario autenticado.**

    **Reglas:**
    - Si el usuario es superadmin, se retornan los roles de todas las sucursales.
    - Si el usuario no es superadmin, se retornan solo los roles de su propia sucursal.

    **Args:**
    - `current`: usuario actual
    - `db`: sesión de base de datos

    **Returns:**
    - `list[RoleSucursalRead]`: lista de roles asociados a la sucursal
    """
    service = UserSucursalRoleService(db)
    return service.get_roles(
        sucursal_id=current.get("sucursal_id"),
        is_superadmin=current.get("is_superadmin", True)
    )
# ----------------------------
# Endpoint que retorna una sucursal por ID
# ----------------------------
@router.get("/{sucursal_id}", response_model=SucursalRead)
def get_sucursal(sucursal_id: int, db: Session = Depends(get_db)):
    """**Obtiene los detalles de una sucursal específica por su ID.**
    
    **Args:**
    - `sucursal_id (int)`: ID de la sucursal
    - `db (Session, optional)`: sesión de base de datos

    **Returns:**
    - `SucursalRead`: detalles de la sucursal

    **Raises:**
    - `HTTPException 404`: si la sucursal no existe
    """
    service = SucursalService(db)
    result = service.get_sucursal(sucursal_id)
    if not result:
        raise HTTPException(status_code=404, detail="Sucursal not found")
    return result
# ----------------------------
# Endpoint para editar una sucursal
# ----------------------------
@router.put("/{sucursal_id}", response_model=SucursalRead)
def update_sucursal(sucursal_id: int, sucursal: SucursalUpdate, db: Session = Depends(get_db)):
    """Actualiza los detalles de una sucursal específica por su ID.

    **Reglas:**
    - Solo se pueden actualizar sucursales existentes.

    **Args:**
    - `sucursal_id (int)`: ID de la sucursal
    - `sucursal (SucursalUpdate)`: datos de la sucursal a actualizar
    - `db (Session, optional)`: sesión de base de datos

    **Returns:**
    - `SucursalRead`: detalles de la sucursal actualizada

    **Raises:**
    - `HTTPException 404`: si la sucursal no existe
    - `HTTPException 400`: si hay un error en la actualización
    """
    service = SucursalService(db)
    try:
        result = service.update_sucursal(sucursal_id, sucursal)
        if not result:
            raise HTTPException(status_code=404, detail="Sucursal not found")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return result
# activate / Deactivate Sucursal
@router.patch("/{sucursal_id}/activate", response_model=SucursalRead)
def activate_sucursal(sucursal_id: int, db: Session = Depends(get_db)):
    """**Activa una sucursal específica por su ID.**

    **Reglas:**
    - Solo se pueden activar sucursales existentes.
    - No se permite activar una sucursal si ya está activa.

    **Args:**
    - `sucursal_id (int)`: ID de la sucursal a activar
    - `db (Session, optional)`: sesión de base de datos

    **Returns:**
    - `SucursalRead`: detalles de la sucursal activada

    **Raises:**
    - `HTTPException 404`: si la sucursal no existe
    - `HTTPException 400`: si hay un error en la activación
    """
    service = SucursalService(db)
    try:
        return service.activate_sucursal(sucursal_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
'''@router.patch("/{sucursal_id}/deactivate", response_model=SucursalRead)
def deactivate_sucursal(sucursal_id: int, db: Session = Depends(get_db)):
    service = SucursalService(db)
    try:
        return service.deactivate_sucursal(sucursal_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
#list Active / Inactive Sucursales    
@router.get("/active/", response_model=List[SucursalRead])
def list_active_sucursales(db: Session = Depends(get_db)):
    service = SucursalService(db)
    return service.list_active_sucursales()

@router.get("/inactive/", response_model=List[SucursalRead])
def list_inactive_sucursales(db: Session = Depends(get_db)):
    service = SucursalService(db)
    return service.list_inactive_sucursales()
@router.delete("/{sucursal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_sucursal(sucursal_id: int, db: Session = Depends(get_db)):
    service = SucursalService(db)
    try:
        service.delete_sucursal(sucursal_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )'''
# ----------------------------
# Endpoint para eliminar una sucursal
# ----------------------------
@router.delete("/{sucursal_id}", status_code=status.HTTP_200_OK)
def delete_sucursal(
    sucursal_id: int,
    db: Session = Depends(get_db)
):
    """**Elimina una sucursal específica por su ID.**

    **Reglas:**
    - Solo se pueden eliminar sucursales existentes.
    - No se permite eliminar una sucursal si tiene usuarios o roles asociados.

    **Args:**
    - `sucursal_id (int)`: ID de la sucursal a eliminar
    - `db (Session, optional)`: sesión de base de datos

    **Returns:**
    - `dict`: mensaje de confirmación

    **Raises:**
    - `HTTPException 404`: si la sucursal no existe
    - `HTTPException 400`: si hay un error en la eliminación
    """
    service = SucursalService(db)
    try:
        return service.delete_sucursal(sucursal_id)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
# ----------------------------
# Endpoint para activar o desactivar una sucursal
# ----------------------------
@router.patch("/{sucursal_id}/toggle-status")
def toggle_sucursal_status(
    sucursal_id: int, 
    db: Session = Depends(get_db)
):
    """**Alterna el estado activo/inactivo de una sucursal específica por su ID.**

    **Reglas:**
    - Solo se pueden activar o desactivar sucursales existentes.
    - No se permite activar una sucursal si ya está activa.
    - No se permite desactivar una sucursal si ya está inactiva o si tiene usuarios asociados.

    **Args:**
    - `sucursal_id (int) `: ID de la sucursal a actualizar
    - `db (Session, optional):` sesión de base de datos

    **Returns:**

    - `dict`: mensaje de confirmación y estado final de la sucursal

    **Raises:**

    - `HTTPException 404`: si la sucursal no existe
    - `HTTPException 400`: si hay conflicto de estado o usuarios asociados
    """
    service = SucursalService(db)
    try:
        is_active = service.toggle_sucursal_status(sucursal_id)
        return {
            "message": "Estado actualizado correctamente",
            "is_active": is_active
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
        
