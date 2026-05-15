from datetime import datetime, timezone

from sqlmodel import Session, select
from sqlalchemy.orm import selectinload
from app.models.role_permission import RolePermission
from app.models.permission import Permission
from typing import Optional
from app.schemas.role_permission import RolePermissionCreate, RolePermissionList, RolePermissionRead, RolePermissionRevoke
class RolePermissionRepository:
    """
    Repositorio para manejar operaciones CRUD sobre RolePermission.
    Interactúa directamente con la base de datos.
    """
    
    def __init__(self, db:Session):
        self.db = db
        
    def create(self, data: RolePermissionCreate, assigned_by: int) -> RolePermission:
        role_permission = RolePermission(**data.model_dump(exclude_unset=True))
        role_permission.assigned_by = assigned_by
        role_permission.assigned_at = datetime.now(timezone.utc)
        self.db.add(role_permission)
        self.db.commit()
        self.db.refresh(role_permission)
        return role_permission
    def get_by_role_and_permission(self, role_id: int, permission_id: int) -> Optional[RolePermission]:
        return self.db.exec(
            select(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission_id,
            )
        ).first()

    def reactivate(self, role_permission: RolePermission, assigned_by: int) -> RolePermission:
        role_permission.is_active = True
        role_permission.revoked_at = None
        role_permission.assigned_by = assigned_by
        role_permission.assigned_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(role_permission)
        return role_permission
    def get(self, role_permission_id: int) -> Optional[RolePermission]:
        return self.db.get(RolePermission, role_permission_id)
    def list_role_permissions_by_role(self, role_id: int) -> list[RolePermission]:
        statement = select(RolePermission).where(RolePermission.role_id == role_id).options(
            selectinload(RolePermission.role),
            selectinload(RolePermission.permission)
        )
        results = self.db.exec(statement)
        return results.all()
    
    def list_all(self) -> list[RolePermission]:
        statement = select(RolePermission).options(
            selectinload(RolePermission.role),
            selectinload(RolePermission.permission)
        )
        results = self.db.exec(statement)
        return results.all()
    
    def revoke(self, role_permission_id: int, data: RolePermissionRevoke) -> Optional[RolePermission]:
        role_permission = self.get(role_permission_id)
        if role_permission:
            for key, value in data.model_dump(exclude_unset=True).items():
                setattr(role_permission, key, value)
            self.db.add(role_permission)
            self.db.commit()
            self.db.refresh(role_permission)
        return role_permission
    
    def delete(self, role_permission_id: int) -> bool:
        role_permission = self.get(role_permission_id)
        if role_permission:
            self.db.delete(role_permission)
            self.db.commit()
            return True
        return False
    def list_active_role_permissions_by_role(self, role_id: int) -> RolePermissionList:
        statement = select(RolePermission).where(
            (RolePermission.role_id == role_id) & 
            (RolePermission.is_active == True)
        ).options(
            selectinload(RolePermission.role),
            selectinload(RolePermission.permission)
        )
        results = self.db.exec(statement).all()
        if not results:
            return None
        role_summary = results[0].role
        permissions = [rp.permission for rp in results if rp.permission is not None]
        return RolePermissionList(role=role_summary, permissions=permissions)
    

    def get_all_permissions(self) -> list:
        return self.db.exec(
            select(Permission).where(Permission.is_active == True)
        ).all()

    def get_role_with_all_permissions(self, role_id: int):
        # Todos los permisos activos
        all_permissions = self.get_all_permissions()

        # Solo los asignados al rol
        assigned = self.db.exec(
            select(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.is_active == True,
            )
        ).all()

        # Mapa rápido permission_id → role_permission_id
        assigned_map = {rp.permission_id: rp.id for rp in assigned}

        return all_permissions, assigned_map