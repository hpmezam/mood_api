from sqlmodel import Session, select
from app.models.user_sucursal_permission import UserSucursalPermission
from typing import Optional
from app.models.user import User
from app.schemas.user_sucursal_permission import UserSucursalPermissionCreate, UserSucursalPermissionRead, UserSucursalPermissionRevoke
class UserSucursalPermissionRepository:
    """
    Repositorio para manejar operaciones CRUD sobre UserSucursalPermission.
    Interactúa directamente con la base de datos.
    """
    
    def __init__(self, db:Session):
        self.db = db
        
    def create(self, data: UserSucursalPermissionCreate) -> UserSucursalPermission:
        user_sucursal_permission = UserSucursalPermission(**data.model_dump(exclude_unset=True))
        self.db.add(user_sucursal_permission)
        self.db.commit()
        self.db.refresh(user_sucursal_permission)
        return user_sucursal_permission
    
    def get(self, user_sucursal_permission_id: int) -> Optional[UserSucursalPermission]:
        return self.db.get(UserSucursalPermission, user_sucursal_permission_id)
        
    def list_all(self) -> list[UserSucursalPermission]:
        return list(self.db.exec(select(UserSucursalPermission)).all())
    
    def revoke(self, user_sucursal_permission_id: int, data: UserSucursalPermissionRevoke) -> Optional[UserSucursalPermission]:
        user_sucursal_permission = self.get(user_sucursal_permission_id)
        if not user_sucursal_permission:
            return None
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(user_sucursal_permission, key, value)
        self.db.add(user_sucursal_permission)
        self.db.commit()
        self.db.refresh(user_sucursal_permission)
        return user_sucursal_permission
    
    def delete(self, user_sucursal_permission_id: int) -> bool:
        user_sucursal_permission = self.get(user_sucursal_permission_id)
        if not user_sucursal_permission:
            return False
        self.db.delete(user_sucursal_permission)
        self.db.commit()
        return True
    
    def get_all_permissions_for_user(self, user_id: int) -> list[str]:
        """
        Retorna todos los permisos de un usuario como lista de códigos.
        """
        user = (
            self.db.exec(
                select(User)
                .where(User.id == user_id)
                .options(
                    # Cargar sucursales del usuario
                    selectinload(User.sucursales)
                    .selectinload(UserSucursal.roles)  # UserSucursalRole
                    .selectinload("role")  # Role
                    .selectinload("permissions")  # Role.permissions
                ,
                    # Cargar permisos directos del usuario en la sucursal
                    selectinload(User.sucursales)
                    .selectinload(UserSucursal.permissions)  # UserSucursalPermission
                )
            )
        ).first()

        if not user:
            return []

        perms = set()
        for user_sucursal in user.sucursales:
            # Permisos por roles
            for usr_role in user_sucursal.roles:
                if usr_role.role:
                    for rp in usr_role.role.permissions:
                        if rp.permission:
                            perms.add(rp.permission.code)
            # Permisos directos de usuario_sucursal
            for usp in user_sucursal.permissions:
                perms.add(usp.permission.code)

        return list(perms)