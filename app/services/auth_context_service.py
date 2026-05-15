from sqlmodel import Session
from fastapi import HTTPException
from app.repositories.user_repository import UserRepository
from app.repositories.user_sucursal_repository import UserSucursalRepository


class AuthContextService:
    def __init__(self, db: Session):
        self.u_repo = UserRepository(db)
        self.us_repo = UserSucursalRepository(db)

    def build_context(self, user_id: int, sucursal_id: int | None = None) -> dict:

        user = self.u_repo.get_with_person(user_id)

        if not user or not user.is_active:
            raise HTTPException(
                status_code=404,
                detail="Usuario no encontrado o inactivo"
            )

        # SUPERADMIN
        if user.is_superadmin:
            return {
                "is_superadmin": True,
                "sucursal": None,
                "roles": [],
                "permissions": ["*"]
            }

        # Usuario normal requiere sucursal
        if sucursal_id is None:
            raise HTTPException(
                status_code=400,
                detail="Se debe proporcionar una sucursal para usuarios no superadmin"
            )

        user_sucursal = self.us_repo.get_by_user_and_sucursal(user_id, sucursal_id)

        if not user_sucursal or not user_sucursal.is_active:
            raise HTTPException(
                status_code=403,
                detail="Usuario no pertenece a esta sucursal o está inactivo"
            )

        roles = set()
        permissions = set()

        for usr_role in user_sucursal.roles:

            if not usr_role.is_active:
                continue

            role = usr_role.role

            if not role or not role.is_active:
                continue

            roles.add((role.id, role.name))

            for rp in role.permissions:

                if not rp.is_active:
                    continue

                if rp.permission and rp.permission.is_active:
                    permissions.add(rp.permission.code)

        return {
            "is_superadmin": False,
            "sucursal": {
                "id": user_sucursal.sucursal.id, # type: ignore
                "name": user_sucursal.sucursal.name # type: ignore
            },
            "roles": [{"id": r[0], "name": r[1]} for r in roles],
            "permissions": list(permissions)
        }

