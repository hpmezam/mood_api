from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import selectinload
from sqlmodel import Session, select

from app.models.production import Production
from app.models.role import Role
from app.models.sale import Sale
from app.models.sucursal import Sucursal
from app.models.user import User
from app.models.user_sucursal import UserSucursal
from app.models.user_sucursal_role import UserSucursalRole
from app.schemas.user_sucursal import UserSucursalCreate


class UserSucursalRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, data: UserSucursalCreate) -> UserSucursal:
        obj = UserSucursal(
            user_id=data.user_id,
            sucursal_id=data.sucursal_id,
            is_active=data.is_active,
            assigned_at=datetime.now(timezone.utc),
            unassigned=None,
        )
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get(self, user_sucursal_id: int) -> Optional[UserSucursal]:
        statement = (
            select(UserSucursal)
            .where(UserSucursal.id == user_sucursal_id)
            .options(
                selectinload(UserSucursal.user),
                selectinload(UserSucursal.sucursal),
            )
        )
        return self.db.exec(statement).first()

    def list_all(self) -> list[UserSucursal]:
        statement = (
            select(UserSucursal)
            .options(
                selectinload(UserSucursal.user),
                selectinload(UserSucursal.sucursal),
            )
        )
        return list(self.db.exec(statement).all())

    def list_by_user(self, user_id: int, only_active: bool = False) -> list[UserSucursal]:
        statement = (
            select(UserSucursal)
            .where(UserSucursal.user_id == user_id)
            .options(
                selectinload(UserSucursal.user),
                selectinload(UserSucursal.sucursal),
            )
        )

        if only_active:
            statement = statement.where(UserSucursal.is_active == True)

        return list(self.db.exec(statement).all())

    def list_by_sucursal(self, sucursal_id: int, only_active: bool = False) -> list[UserSucursal]:
        statement = (
            select(UserSucursal)
            .where(UserSucursal.sucursal_id == sucursal_id)
            .options(
                selectinload(UserSucursal.user),
                selectinload(UserSucursal.sucursal),
            )
        )

        if only_active:
            statement = statement.where(UserSucursal.is_active == True)

        return list(self.db.exec(statement).all())

    def get_by_user_and_sucursal(self, user_id: int, sucursal_id: int) -> Optional[UserSucursal]:
        statement = (
            select(UserSucursal)
            .where(
                UserSucursal.user_id == user_id,
                UserSucursal.sucursal_id == sucursal_id,
            )
            .options(
                selectinload(UserSucursal.user),
                selectinload(UserSucursal.sucursal),
            )
        )
        return self.db.exec(statement).first()

    def list_users_by_sucursal(self, sucursal_id: int) -> list[User]:
        statement = (
            select(User)
            .join(UserSucursal, User.id == UserSucursal.user_id)
            .where(
                UserSucursal.sucursal_id == sucursal_id,
                UserSucursal.is_active == True,
            )
        )
        return list(self.db.exec(statement).all())

    def list_sucursales_by_user(self, user_id: int) -> list[Sucursal]:
        statement = (
            select(Sucursal)
            .join(UserSucursal, Sucursal.id == UserSucursal.sucursal_id)
            .where(
                UserSucursal.user_id == user_id,
                UserSucursal.is_active == True,
            )
        )
        return list(self.db.exec(statement).all())

    def activate(self, obj: UserSucursal) -> UserSucursal:
        obj.is_active = True
        obj.unassigned = None
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def deactivate(self, obj: UserSucursal) -> UserSucursal:
        obj.is_active = False
        obj.unassigned = datetime.now(timezone.utc)
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def toggle_status(self, obj: UserSucursal) -> UserSucursal:
        obj.is_active = not obj.is_active
        obj.unassigned = None if obj.is_active else datetime.now(timezone.utc)

        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get_users_and_roles_by_sucursal(self, sucursal_id: int, only_active: bool = True):
        statement = (
            select(UserSucursal, User, Role, Sucursal)
            .join(User, User.id == UserSucursal.user_id)
            .join(Sucursal, Sucursal.id == UserSucursal.sucursal_id)
            .join(UserSucursalRole, UserSucursalRole.user_sucursal_id == UserSucursal.id)
            .join(Role, Role.id == UserSucursalRole.role_id)
            .where(
                UserSucursal.sucursal_id == sucursal_id,
                UserSucursalRole.is_active == True,
            )
        )

        if only_active:
            statement = statement.where(UserSucursal.is_active == True)

        return list(self.db.exec(statement).all())

    def delete(self, obj: UserSucursal) -> None:
        has_roles = self.db.exec(
            select(UserSucursalRole).where(UserSucursalRole.user_sucursal_id == obj.id)
        ).first()
        if has_roles:
            raise Exception("No se puede eliminar: existen relaciones en UserSucursalRole.")

        has_production = self.db.exec(
            select(Production).where(Production.user_sucursal_id == obj.id)
        ).first()
        if has_production:
            raise Exception("No se puede eliminar: existen relaciones en Production.")

        has_sales = self.db.exec(
            select(Sale).where(Sale.user_sucursal_id == obj.id)
        ).first()
        if has_sales:
            raise Exception("No se puede eliminar: existen relaciones en Sale.")

        self.db.delete(obj)
        self.db.commit()
        
    def exists_user_sucursal(self, user_id: int, sucursal_id: int, only_active: bool = True) -> bool:
        statement = select(UserSucursal).where(
            UserSucursal.user_id == user_id,
            UserSucursal.sucursal_id == sucursal_id,
        )

        if only_active:
            statement = statement.where(UserSucursal.is_active == True)

        return self.db.exec(statement).first() is not None
    
    def get_active(self, user_id: int, sucursal_id: int) -> Optional[UserSucursal]:
        statement = (
            select(UserSucursal)
            .where(
                UserSucursal.user_id == user_id,
                UserSucursal.sucursal_id == sucursal_id,
                UserSucursal.is_active == True,
            )
        )
        return self.db.exec(statement).first()
    
    def get_active_by_user_id(self, user_id: int) -> Optional[UserSucursal]:
        statement = select(UserSucursal).where(
            UserSucursal.user_id == user_id,
            UserSucursal.is_active == True
        )
        return self.db.exec(statement).first()