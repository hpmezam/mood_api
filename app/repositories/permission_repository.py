from sqlmodel import Session, select
from app.models.permission import Permission
from typing import Optional
from app.schemas.permission import PermissionCreate, PermissionRead, PermissionUpdate
from app.models.user import User
from sqlalchemy.orm import selectinload
from sqlalchemy.exc import IntegrityError
class PermissionRepository:
    """
    Repositorio para manejar operaciones CRUD sobre Permisos.
    Interactúa directamente con la base de datos.
    """
    
    def __init__(self, db:Session):
        self.db = db

    # ------------------------------------------------------------------
    # Crear permiso
    # ------------------------------------------------------------------  
    def create(self, data: PermissionCreate) -> Permission:
        try:
            permission = Permission(**data.model_dump(exclude_unset=True))
            self.db.add(permission)
            self.db.commit()
            self.db.refresh(permission)
            return permission
        except IntegrityError:
            self.db.rollback()
            raise ValueError("No se pudo crear el permiso porque ya existia un registro con esos datos")
    
    def get(self, permission_id: int) -> Optional[Permission]:
        return self.db.get(Permission, permission_id)
    
    def get_by_code(self, code:str) -> Permission | None:
        statement = select(Permission).where(Permission.code == code)
        return self.db.exec(statement).first()
        
    def list_all(self) -> list[Permission]:
        return list(self.db.exec(select(Permission)).all())
    
    def list_enabled(self) -> list[Permission]:
        return list(
            self.db.exec(
                select(Permission).where(Permission.is_active == True)
            ).all()
        )
    
    def update(self, permission_id: int, data: dict) -> Optional[Permission]:
        permission = self.get(permission_id)
        if not permission:
            return None

        try:
            for key, value in data.items():
                setattr(permission, key, value)

            self.db.add(permission)
            self.db.commit()
            self.db.refresh(permission)
            return permission

        except IntegrityError:
            self.db.rollback()
            raise ValueError("No se pudo actualizar el permiso por conflicto de datos")
    
    def delete(self, permission_id: int) -> bool:
        permission = self.get(permission_id)
        if not permission:
            return False
        self.db.delete(permission)
        self.db.commit()
        return True

    def toggle_permission_status(self, permission: Permission) -> None:
        permission.is_active = not permission.is_active
        self.db.commit()
        self.db.refresh(permission)
        

    def has_relations(self, permission_id: int) -> bool:
        permission = self.get(permission_id)
        if not permission:
            return False
        return bool(permission.roles or permission.users)
