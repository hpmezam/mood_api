from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import List
from sqlmodel import Session
from app.db.session import get_db
from app.services.user_sucursal_role_service import UserSucursalRoleService
from app.repositories.user_sucursal_role_repository import UserSucursalRoleRepository
from app.repositories.user_sucursal_repository import UserSucursalRepository
from app.schemas.user_sucursal_role import UserSucursalRoleCreate, UserSucursalRoleRead, UserSucursalRoleUpdate, UserSucursalRoleReadList, USRRead
from app.utils.auth import get_current_user
router = APIRouter(prefix="/user_sucursal_roles", tags=["UserSucursalRoles"], dependencies=[Depends(get_current_user)])
# ----------------------------
# CRUD UserSucursalRole
# ----------------------------
# Create UserSucursalRole
@router.post("/", response_model=UserSucursalRoleRead)
def create_user_sucursal_role(data: UserSucursalRoleCreate, db: Session = Depends(get_db)):
    """**Crea un nuevo UserSucursalRole aplicando reglas de negocio.**
    
    **Reglas:**
    - Un UserSucursalRole no puede tener el mismo nombre que otro existente.

    **Args:**
    - `data (UserSucursalRoleCreate)`: datos del UserSucursalRole a crear
    - `db (Session, optional)`: sesión de base de datos

    **Returns:**
    - `UserSucursalRoleRead`: UserSucursalRole creado

    **Raises:**
    - `HTTPException 400`: si hay conflicto de UserSucursalRole
    """
    usr_serv = UserSucursalRoleService(db)
    try:
        return usr_serv.create_usr(data)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
        
   # List UserSucursalRoles     
@router.get("/", response_model=List[USRRead])
def list_user_sucursal_roles(db: Session = Depends(get_db)):
    """**Retorna todos los UserSucursalRoles registrados.**"""

    usr_serv = UserSucursalRoleService(db)
    return usr_serv.list_user_sucursal_roles()


# Get UserSucursalRole by ID
@router.get("/{user_sucursal_role_id}", response_model=UserSucursalRoleRead)
def get_user_sucursal_role(user_sucursal_role_id: int, db: Session = Depends(get_db)):
    """**Obtiene los detalles de un UserSucursalRole específico por su ID.**
    
    **Args:**
    - `user_sucursal_role_id (int)`: ID del UserSucursalRole
    - `db (Session, optional)`: sesión de base de datos

    **Returns:**
    - `UserSucursalRoleRead`: detalles del UserSucursalRole

    **Raises:**
    - `HTTPException 404`: si el UserSucursalRole no existe
    """
    service = UserSucursalRoleService(db)
    result = service.get_user_sucursal_role(user_sucursal_role_id)
    if not result:
        raise HTTPException(status_code=404, detail="UserSucursalRole not found")
    return result
# # Update UserSucursalRole
# @router.put("/{user_sucursal_role_id}", response_model=UserSucursalRoleRead)
# def update_user_sucursal_role(user_sucursal_role_id: int, user_sucursal_role: UserSucursalRoleUpdate, db: Session = Depends(get_db)):
#     user_sucursal_role_repository = UserSucursalRoleRepository(db)
#     user_sucursal_repository = UserSucursalRepository(db)
#     service = UserSucursalRoleService(user_sucursal_role_repository, user_sucursal_repository)
#     result = service.update_user_sucursal_role(user_sucursal_role_id, user_sucursal_role)
#     if not result:
#         raise HTTPException(status_code=404, detail="UserSucursalRole not found")
#     return result
# # Delete UserSucursalRole
# @router.delete("/{user_sucursal_role_id}", status_code=status.HTTP_204_NO_CONTENT)
# def delete_user_sucursal_role(user_sucursal_role_id: int, db: Session = Depends(get_db)):
#     user_sucursal_role_repository = UserSucursalRoleRepository(db)
#     user_sucursal_repository = UserSucursalRepository(db)
#     service = UserSucursalRoleService(user_sucursal_role_repository, user_sucursal_repository)
#     success = service.delete_user_sucursal_role(user_sucursal_role_id)
#     if not success:
#         raise HTTPException(status_code=404, detail="UserSucursalRole not found")
#     return None
# # Revoke UserSucursalRole
# @router.post("/{user_sucursal_role_id}/revoke", response_model=UserSucursalRoleRead)
# def revoke_user_sucursal_role(user_sucursal_role_id: int, db: Session = Depends(get_db)):
#     user_sucursal_role_repository = UserSucursalRoleRepository(db)
#     user_sucursal_repository = UserSucursalRepository(db)
#     service = UserSucursalRoleService(user_sucursal_role_repository, user_sucursal_repository)
#     result = service.revoke_user_sucursal_role(user_sucursal_role_id)
#     if not result:
#         raise HTTPException(status_code=404, detail="UserSucursalRole not found")
#     return result