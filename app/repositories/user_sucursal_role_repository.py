from sqlmodel import Session, select
from sqlalchemy.orm import selectinload
from datetime import datetime, timezone
from app.models.user_sucursal_role import UserSucursalRole
from app.models.user_sucursal import UserSucursal
from app.models.sucursal import Sucursal
from app.models.role import Role
from app.models.user import User
from typing import Optional
from app.schemas.user_sucursal_role import UserSucursalRoleCreate, UserSucursalRoleUpdate
class UserSucursalRoleRepository:
    def __init__(self, session: Session):
        """
        Inicializa el repositorio con una sesión de base de datos.

        Args:
            db (Session): sesión activa de SQLModel
        """
        self.db = session
        
    # ------------------------------------------------------------------
    # Crear UserSucursalRole
    # ------------------------------------------------------------------
    def create(self, data: UserSucursalRoleCreate) -> UserSucursalRole:
        """
        Persiste un nuevo user-sucursal-rol en la base de datos.

        Args:
            data (UserSucursalRoleCreate): datos del user-sucursal-rol

        Returns:
            Person: persona creada
        """
        user = UserSucursalRole(**data.model_dump(exclude_unset=True))
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
    
    def get(self, user_sucursal_role_id: int) -> Optional[UserSucursalRole]:
        return self.db.get(UserSucursalRole, user_sucursal_role_id)
    
    def list_all(self) -> list[UserSucursalRole]:
        statement = select(UserSucursalRole).options(
            selectinload(UserSucursalRole.user_sucursal).selectinload(UserSucursal.users), # type: ignore
            selectinload(UserSucursalRole.user_sucursal).selectinload(UserSucursal.sucursal), # type: ignore
            selectinload(UserSucursalRole.role) # type: ignore
        )
        results = self.db.exec(statement)
        return list(results.all())
    
    def update(self, user_sucursal_role_id: int, data: UserSucursalRoleUpdate) -> Optional[UserSucursalRole]:
        user_sucursal_role = self.get(user_sucursal_role_id)
        if not user_sucursal_role:
            return None
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(user_sucursal_role, key, value)
        self.db.add(user_sucursal_role)
        self.db.commit()
        self.db.refresh(user_sucursal_role)
        return user_sucursal_role
    def revoke(self, user_sucursal_role_id: int) -> Optional[UserSucursalRole]:
        user_sucursal_role = self.get(user_sucursal_role_id)
        if not user_sucursal_role:
            return None
        user_sucursal_role.is_active = False
        user_sucursal_role.revoked_at = datetime.now(timezone.utc)
        self.db.add(user_sucursal_role)
        self.db.commit()
        self.db.refresh(user_sucursal_role)
        return user_sucursal_role
    def delete(self, user_sucursal_role_id: int) -> bool:
        user_sucursal_role = self.get(user_sucursal_role_id)
        if not user_sucursal_role:
            return False
        self.db.delete(user_sucursal_role)
        self.db.commit()
        return True
    def get_by_user_sucursal_and_role(self, user_sucursal_id: int, role_id: int) -> Optional[UserSucursalRole]:
        statement = select(UserSucursalRole).where(
            UserSucursalRole.user_sucursal_id == user_sucursal_id,
            UserSucursalRole.role_id == role_id
        )
        result = self.db.exec(statement).first()
        return result
    
    def get_active_roles_by_user_sucursal(self, user_sucursal_id: int) -> list[UserSucursalRole]:
        statement = select(UserSucursalRole).where(
            UserSucursalRole.user_sucursal_id == user_sucursal_id,
            UserSucursalRole.is_active == True
        )
        results = list(self.db.exec(statement).all())
        return results
    
    def get_all_roles_for_users(self, user_id: int) -> list[Role]:
        """
        Retorna todos los roles asociados a un usuario, independientemente de la sucursal.
        
        - user_id: ID del usuario
        - Devuelve una lista de objetos Role
        """
        statement = (
            select(Role)
            .join(UserSucursalRole, UserSucursalRole.role_id == Role.id) # type: ignore
            .join(User, User.id == UserSucursalRole.user_sucursal_id) # type: ignore
            .where(User.id == user_id)
        )
        return list(self.db.exec(statement).all())
    
    def deactivate(self, id:int) -> None:
        usr = self.get(id)
        
        if not usr:
            return
        
        usr.is_active = False
        usr.revoked_at = datetime.now(timezone.utc)
        
        self.db.add(usr)
    
    def get_roles(self, sucursal_id: int | None = None):

        statement = (
            select(
                Role.name,
                Sucursal.name
            ).distinct()
            .join(UserSucursalRole, Role.id == UserSucursalRole.role_id) #type: ignore
            .join(UserSucursal, UserSucursal.id == UserSucursalRole.user_sucursal_id) #type: ignore
            .join(Sucursal, Sucursal.id == UserSucursal.sucursal_id) #type: ignore
            .where(
                Role.is_active == True,
                UserSucursalRole.is_active == True,
                UserSucursal.is_active == True,
                Sucursal.is_active == True
            )
        )

        if sucursal_id:
            statement = statement.where(Sucursal.id == sucursal_id)

        return self.db.exec(statement).all()
        