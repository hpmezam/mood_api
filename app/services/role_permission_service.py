from sqlmodel import Session, select
from app.models import role
from app.repositories.role_permission_repository import RolePermissionRepository
from app.schemas.role import RoleSummary
from app.schemas.role_permission import RolePermissionCreate, RolePermissionList, RolePermissionRead, RolePermissionRevoke
from app.models.role_permission import RolePermission
from app.models.role import Role
from app.schemas.role_permission import RoleWithAllPermissions, PermissionWithAssigned
from typing import Optional
class RolePermissionService:
    """
    Lógica de negocio de RolePermission.
    Aquí podemos agregar reglas, validaciones y auditoría.
    """
    
    def __init__(self, db: Session):
        self.repository = RolePermissionRepository(db)
        
    def create_role_permission(self, data: RolePermissionCreate, user: int) -> RolePermission:
        role = self.repository.db.get(Role, data.role_id)
        if not role:
            raise ValueError(f"El rol con ID {data.role_id} no existe")

        existing = self.repository.get_by_role_and_permission(data.role_id, data.permission_id)

        if existing:
            if existing.is_active:
                raise ValueError("El permiso ya está asignado a este rol")
            return self.repository.reactivate(existing, assigned_by=user)
        
        return self.repository.create(data, assigned_by=user)
    
    def get_role_permission(self, role_permission_id: int) -> Optional[RolePermission]:
        return self.repository.get(role_permission_id)
        
    def list_role_permissions(self) -> list[RolePermission]:
        return self.repository.list_all()
    def list_role_permissions_by_role(self, role_id: int) -> list[RolePermission]:
        return self.repository.list_role_permissions_by_role(role_id)
    
    def revoke_role_permission(self, role_permission_id: int, data: RolePermissionRevoke) -> Optional[RolePermission]:
        role_permission = self.repository.get(role_permission_id)
        if not role_permission:
            raise ValueError(f"La asignación de permiso con ID {role_permission_id} no existe")
        if not role_permission.is_active:
            raise ValueError("La asignación de permiso ya está revocada")
        return self.repository.revoke(role_permission_id, data)
    
    def delete_role_permission(self, role_permission_id: int) -> bool:
        return self.repository.delete(role_permission_id)
    def list_active_role_permissions_by_role(self, role_id: int) -> RolePermissionList:
        return self.repository.list_active_role_permissions_by_role(role_id)
    def get_role_permissions_with_all(self, role_id: int):

        role = self.repository.db.get(Role, role_id)
        if not role:
            raise ValueError(f"El rol con ID {role_id} no existe")

        all_permissions, assigned_map = self.repository.get_role_with_all_permissions(role_id)

        permissions = [
            PermissionWithAssigned(
                id=p.id,
                code=p.code,
                assigned=p.id in assigned_map,
                role_permission_id=assigned_map.get(p.id),
            )
            for p in all_permissions
        ]

        return RoleWithAllPermissions(
            role=RoleSummary(id=role.id, name=role.name, description=role.description),
            permissions=permissions,
        )