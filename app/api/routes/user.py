from fastapi import APIRouter, HTTPException,Depends, status
from pydantic import BaseModel
from typing import List
from sqlmodel import Session
from app.db.session import get_db
from app.services.user_service import UserService
from app.services.user_sucursal_role_service import UserSucursalRoleService
from app.schemas.user import UserCreate, UserRead, UserUpdate
from app.schemas.user_sucursal_role import UserSucursalRoleCreateWithAssignments, UserSucursalRoleUpdateWithAssignments
from app.utils.auth import get_current_user


router = APIRouter(prefix="/users", tags=["Users"],dependencies=[Depends(get_current_user)])
# ----------------------------
# CRUD User
# ----------------------------
# Create User
@router.post("/", response_model=UserRead)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    """
    **Crea un nuevo usuario sin asignaciones de rol o sucursal.**

    **Uso:**
    - Para crear un usuario básico sin asignarle un rol o sucursal específico.

    **Reglas de Negocio:**
    - El nombre de usuario debe ser único en el sistema.
    """
    service = UserService(db)
    try:
        return service.create_user(user)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
# Create User with Role and Sucursal
@router.post("/with-assignments")
def create_user_with_assignments(
    data: UserSucursalRoleCreateWithAssignments, 
    db: Session = Depends(get_db), 
    current_user=Depends(get_current_user)
):
    """
    **Crea un usuario junto con sus asignaciones de rol y sucursal.**
    
    **Uso:**
    - Permite crear un usuario y asignarle un rol específico en una sucursal de forma simultánea.
    
    **Reglas de Negocio:**
    - El nombre de usuario debe ser único en el sistema.
    - El rol asignado debe existir en el sistema.
    - La sucursal asignada debe existir en el sistema.
    """
    service = UserSucursalRoleService(db)
    try:
        service.create_user_with_assignments(data, current_user)
        return {"message": "Usuario creado con asignaciones de rol y sucursal exitosamente"}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
        
@router.patch("/with-assignments/{user_sucursal_id}", status_code=200)
def update_user_with_assignments(
    user_sucursal_id: int,
    data: UserSucursalRoleUpdateWithAssignments,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    service = UserSucursalRoleService(db)
    return service.update_user_with_assignments(user_sucursal_id, data, current_user)
# List Users       
@router.get("/", response_model=List[UserRead])
def list_users(db: Session = Depends(get_db)):
    """
    **Obtiene una lista de todos los usuarios registrados en el sistema.**

    **Uso:**
    - Para visualizar todos los usuarios existentes, independientemente de su estado o asignaciones.
    """
    service = UserService(db)
    return service.list_users()
# Get User by ID
@router.get("/{id}", response_model=UserRead)
def get_user(id: int, db: Session = Depends(get_db)):
    """**Obtiene los detalles de un usuario específico por su ID.**
    
    **Uso:**
    - Para visualizar la información de un usuario en particular, incluyendo sus asignaciones de rol y sucursal si las tiene.
    """
    service = UserService(db)
    result = service.get_user(id)
    if not result:
        raise HTTPException(status_code=404, detail="User not found")
    return result
# Update User
@router.put("/{id}", response_model=UserRead)
def update_user(id: int, user: UserUpdate, db: Session = Depends(get_db)):
    """**Actualiza la información de un usuario específico por su ID.**
    **Uso:**
    - Para modificar los datos de un usuario existente, incluyendo sus asignaciones de rol y sucursal si las tiene.
    """
    try:
        service = UserService(db)
        result = service.update_user(id, user)
        if not result:
            raise HTTPException(status_code=404, detail="User not found")
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )   
'''
# activate / Deactivate User
@router.patch("/{user_id}/activate", response_model=UserRead)
def activate_user(user_id: int, db: Session = Depends(get_db)):
    service = UserService(db)
    try:
        return service.activate_user(user_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.patch("/{user_id}/deactivate", response_model=UserRead)
def deactivate_user(user_id: int, db: Session = Depends(get_db)):
    service = UserService(db)
    try:
        return service.deactivate_user(user_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
'''
# Toggle User Status
@router.patch("/{id}/toggle-status")
def toggle_user_status(id: int, db: Session = Depends(get_db)):
    """**Alterna el estado activo/inactivo de un usuario específico por su ID.**
    
    **Uso:**
    - Para activar o desactivar un usuario existente, dependiendo de su estado actual."""
    service = UserService(db)
    try:
        return {
            "message": "User status toggled successfully",
            "user": service.toggle_user_status(id).is_active
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))