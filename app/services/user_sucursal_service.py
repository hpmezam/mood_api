from fastapi import HTTPException
from sqlmodel import Session

from app.models.user_sucursal import UserSucursal
from app.repositories.sucursal_repository import SucursalRepository
from app.repositories.user_repository import UserRepository
from app.repositories.user_sucursal_repository import UserSucursalRepository
from app.schemas.person import PersonUpdate
from app.schemas.user_sucursal import UserProfileUpdate, UserSucursalCreate
from app.services.person_service import PersonService
from app.services.user_service import UserService


class UserSucursalService:
    def __init__(self, db: Session):
        self.db = db
        self.us_repo = UserSucursalRepository(db)
        self.s_repo = SucursalRepository(db)
        self.u_repo = UserRepository(db)

        self.u_serv = UserService(db)
        self.p_serv = PersonService(db)

    def create_user_sucursal(self, data: UserSucursalCreate) -> UserSucursal:
        sucursal = self.s_repo.get(data.sucursal_id)
        if not sucursal:
            raise ValueError(f"La sucursal con ID {data.sucursal_id} no existe")
        if not sucursal.is_active:
            raise ValueError(f"La sucursal con ID {data.sucursal_id} está inactiva")

        user = self.u_repo.get(data.user_id)
        if not user:
            raise ValueError(f"El usuario con ID {data.user_id} no existe")
        if not user.is_active:
            raise ValueError(f"El usuario con ID {data.user_id} está inactivo")

        existing = self.us_repo.get_by_user_and_sucursal(data.user_id, data.sucursal_id)
        if existing:
            raise ValueError("La relación entre el usuario y la sucursal ya existe")

        return self.us_repo.create(data)

    def get_user_sucursal(self, user_sucursal_id: int) -> UserSucursal | None:
        return self.us_repo.get(user_sucursal_id)

    def list_user_sucursales(self) -> list[UserSucursal]:
        return self.us_repo.list_all()

    def list_user_sucursales_by_user(self, user_id: int) -> list[UserSucursal]:
        return self.us_repo.list_by_user(user_id)

    def list_active_user_sucursales_by_sucursal(self, sucursal_id: int) -> list[UserSucursal]:
        return self.us_repo.list_by_sucursal(sucursal_id, only_active=True)

    def activate_user_sucursal(self, user_sucursal_id: int) -> UserSucursal:
        obj = self.us_repo.get(user_sucursal_id)
        if not obj:
            raise ValueError("Relación no encontrada")
        if obj.is_active:
            raise ValueError("La relación ya está activa")

        user = self.u_repo.get(obj.user_id)
        sucursal = self.s_repo.get(obj.sucursal_id)

        if not user or not user.is_active:
            raise ValueError("No se puede activar: el usuario está inactivo o no existe")

        if not sucursal or not sucursal.is_active:
            raise ValueError("No se puede activar: la sucursal está inactiva o no existe")

        return self.us_repo.activate(obj)

    def deactivate_user_sucursal(self, user_sucursal_id: int) -> UserSucursal:
        obj = self.us_repo.get(user_sucursal_id)
        if not obj:
            raise ValueError("Relación no encontrada")
        if not obj.is_active:
            raise ValueError("La relación ya está inactiva")

        return self.us_repo.deactivate(obj)

    def get_users_by_sucursal(self, sucursal_id: int):
        sucursal = self.s_repo.get(sucursal_id)
        if not sucursal:
            raise ValueError("La sucursal no existe")
        return self.us_repo.list_users_by_sucursal(sucursal_id)

    def get_sucursales_by_user(self, user_id: int):
        user = self.u_repo.get(user_id)
        if not user:
            raise ValueError("El usuario no existe")
        return self.us_repo.list_sucursales_by_user(user_id)

    def list_users_by_sucursal_with_roles(self, sucursal_id: int, only_active: bool = True):
        rows = self.us_repo.get_users_and_roles_by_sucursal(sucursal_id, only_active=only_active)

        if not rows:
            sucursal = self.s_repo.get(sucursal_id)
            return {
                "sucursal": {
                    "id": sucursal.id,
                    "name": sucursal.name,
                } if sucursal else None,
                "usuarios": []
            }

        sucursal = rows[0][3]
        grouped: dict[int, dict] = {}

        for user_sucursal, user, role, _ in rows:
            if user_sucursal.id not in grouped:
                full_name = user.username
                if getattr(user, "person", None):
                    full_name = f"{user.person.first_name} {user.person.last_name}"

                grouped[user_sucursal.id] = {
                    "user_sucursal_id": user_sucursal.id,
                    "user_id": user.id,
                    "username": user.username,
                    "full_name": full_name,
                    "is_active": user_sucursal.is_active,
                    "roles": [],
                }

            grouped[user_sucursal.id]["roles"].append({
                "id": role.id,
                "name": role.name,
            })

        return {
            "sucursal": {
                "id": sucursal.id,
                "name": sucursal.name,
            },
            "usuarios": list(grouped.values())
        }

    def update_by_user_sucursal(self, user_sucursal_id: int, data: UserProfileUpdate):
        obj = self.us_repo.get(user_sucursal_id)
        if not obj:
            raise ValueError("Relación usuario-sucursal no encontrada")

        user = self.u_repo.get(obj.user_id)
        if not user:
            raise ValueError("Usuario no encontrado")

        if not user.person:
            raise ValueError("El usuario no tiene persona asociada")

        self.u_serv.update_user_sucursal_profile(user.id, data.username)

        person_data = PersonUpdate(
            first_name=data.first_name,
            last_name=data.last_name,
        )
        self.p_serv.update_person(user.person.id, person_data)

        # El cambio de role_id aquí no lo aplico porque depende de tu módulo UserSucursalRole.
        # Debe hacerse desde su propio service/repository.
        # Si quieres, luego te lo conecto bien.

        return "Perfil actualizado exitosamente"

    def toggle_user_sucursal_status(self, user_sucursal_id: int) -> bool:
        obj = self.us_repo.get(user_sucursal_id)
        if not obj:
            raise ValueError("Relación no encontrada")

        if not obj.is_active:
            user = self.u_repo.get(obj.user_id)
            sucursal = self.s_repo.get(obj.sucursal_id)

            if not user or not user.is_active:
                raise ValueError("No se puede activar la relación porque el usuario está inactivo")

            if not sucursal or not sucursal.is_active:
                raise ValueError("No se puede activar la relación porque la sucursal está inactiva")

        updated = self.us_repo.toggle_status(obj)
        return updated.is_active

    def delete_user_sucursal(self, user_sucursal_id: int) -> None:
        obj = self.us_repo.get(user_sucursal_id)
        if not obj:
            raise ValueError("Relación no encontrada")

        self.us_repo.delete(obj)

    def get_users(self, sucursal_id: int | None = None, is_admin: bool = False, is_active: bool | None = None):
        if not is_admin and sucursal_id is not None:
            sucursal = self.s_repo.get(sucursal_id)
            if not sucursal:
                raise HTTPException(status_code=404, detail="La sucursal no existe")
            if not sucursal.is_active:
                raise HTTPException(status_code=400, detail="La sucursal está inactiva")

        rows = self.us_repo.get_users_and_roles_by_sucursal(sucursal_id, only_active=is_active if is_active is not None else False)
        return rows