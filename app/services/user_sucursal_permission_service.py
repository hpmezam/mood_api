from sqlmodel import Session, select
from app.repositories.user_sucursal_permission_repository import UserSucursalPermissionRepository
from app.schemas.user_sucursal_permission import UserSucursalPermissionCreate, UserSucursalPermissionRead, UserSucursalPermissionRevoke
from app.models.user_sucursal_permission import UserSucursalPermission
from typing import Optional
class UserSucursalPermissionService:
    """
    Lógica de negocio de UserSucursalPermission.
    Aquí podemos agregar reglas, validaciones y auditoría.
    """
    
    def __init__(self, db: Session):
        self.repository = UserSucursalPermissionRepository(db)
        
    def create_user_sucursal_permission(self, data: UserSucursalPermissionCreate) -> UserSucursalPermission:
        user_sucursal_permission = self.repository.create(data)
        return user_sucursal_permission
    
    def get_user_sucursal_permission(self, user_sucursal_permission_id: int) -> Optional[UserSucursalPermission]:
        return self.repository.get(user_sucursal_permission_id)
        
    def list_user_sucursal_permissions(self) -> list[UserSucursalPermission]:
        return self.repository.list_all()
    
    def revoke_user_sucursal_permission(self, user_sucursal_permission_id: int, data: UserSucursalPermissionRevoke) -> Optional[UserSucursalPermission]:
        return self.repository.revoke(user_sucursal_permission_id, data)
    
    def delete_user_sucursal_permission(self, user_sucursal_permission_id: int) -> bool:
        return self.repository.delete(user_sucursal_permission_id)