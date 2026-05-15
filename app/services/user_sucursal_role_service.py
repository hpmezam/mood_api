from sqlmodel import Session, select
from app.models import role
from fastapi import HTTPException
from app.repositories.user_sucursal_role_repository import UserSucursalRoleRepository
from app.repositories.user_sucursal_repository import UserSucursalRepository
from app.repositories.role_repository import RoleRepository
from app.schemas.sucursal import SucursalSummary
from app.schemas.user import UserSummary
from app.schemas.user_sucursal import UserSucursalCreate
from app.schemas.user_sucursal_role import UserSucursalRoleCreate, UserSucursalRoleCreateWithAssignments, UserSucursalRoleRead, UserSucursalRoleReadList, UserSucursalRoleUpdate, USRRead
from app.models.user_sucursal_role import UserSucursalRole
from app.models.user_sucursal import UserSucursal
from app.models.sucursal import Sucursal
from app.models.user import User
from app.models.role import Role
from app.services.sucursal_service import SucursalService
from app.services.user_service import UserService
from app.services.user_sucursal_service import UserSucursalService
from datetime import datetime
from app.utils.security import hash_password
class UserSucursalRoleService:
    def __init__(self, db: Session):
        """
        Inicializa el servicio con una sesión de base de datos.
        
        Args:
            db (Session): sesión activa de SQLModel
        """
        self.session = db
        self.usr_repo = UserSucursalRoleRepository(db)
        self.us_rep = UserSucursalRepository(db)
        self.r_repo = RoleRepository(db)
        self.user_service = UserService(db)
        self.user_sucursal_service = UserSucursalService(db)
        self.sucursal_service = SucursalService(db)

        
    # ------------------------------------------------------------------
    # Crear UserSucursalRole
    # ------------------------------------------------------------------
    def create_usr(self, data: UserSucursalRoleCreate) -> UserSucursalRole:
        
        # Validar UserSucursal
        us = self.us_rep.get(data.user_sucursal_id)
        if not us:
            raise ValueError(f"El UserSucursal  con ID {data.user_sucursal_id} no existe")

        if not us.is_active:
            raise ValueError(f"El UserSucursal con ID {data.user_sucursal_id} esta desactivada")
        
        #  Validar Role
        role = self.r_repo.get(data.role_id)
        if not role:
            raise ValueError(f"El Role con ID {data.role_id} no existe")
        
        # Revocar roles activos
        active_roles = self.usr_repo.get_active_roles_by_user_sucursal(
            data.user_sucursal_id
        )
        
        for usr_role in active_roles:
            self.usr_repo.deactivate(usr_role.id) #type:ignore
            
        # Ver si ya existe la relación
        existing_relation = self.usr_repo.get_by_user_sucursal_and_role(
            data.user_sucursal_id, data.role_id
        )

        if existing_relation:
            existing_relation.is_active = True
            existing_relation.revoked_at = None
            self.usr_repo.db.add(existing_relation)
            self.usr_repo.db.commit()
            self.usr_repo.db.refresh(existing_relation)
            return existing_relation

        user_sucursal_role = self.usr_repo.create(data)
        self.usr_repo.db.commit()
        self.usr_repo.db.refresh(user_sucursal_role)

        return user_sucursal_role


    
    def get_user_sucursal_role(self, user_sucursal_role_id: int) -> UserSucursalRole | None:
        return self.usr_repo.get(user_sucursal_role_id)
    
    def list_user_sucursal_roles(self) -> list[USRRead]:
        rows = self.usr_repo.list_all()
        result = []

        for r in rows:
            user_summary = UserSummary.model_validate(r.user_sucursal.users.dict())
            sucursal_summary = SucursalSummary.model_validate(r.user_sucursal.sucursal.dict())

            result.append(
                UserSucursalRoleReadList.model_validate({
                    "id": r.id,
                    "is_active": r.is_active,
                    "assigned_at": r.assigned_at,
                    "user_sucursal_id": r.user_sucursal_id,
                    "revoked_at": r.revoked_at,
                    "user": user_summary,
                    "sucursal": sucursal_summary,
                    "role": r.role  # si role es SQLModel, hacer lo mismo
                })
            )

        return rows
        pass
    
    def update_user_sucursal_role(self, user_sucursal_role_id: int, data: UserSucursalRoleUpdate) -> UserSucursalRole | None:
        return self.usr_repo.update(user_sucursal_role_id, data)
    
    def delete_user_sucursal_role(self, user_sucursal_role_id: int) -> bool:
        return self.usr_repo.delete(user_sucursal_role_id)
    def revoke_user_sucursal_role(self, user_sucursal_role_id: int) -> UserSucursalRole | None:
        return self.usr_repo.revoke(user_sucursal_role_id)
        
        
    def get_roles(self, sucursal_id: int | None, is_superadmin: bool):

        if not is_superadmin:
            if not sucursal_id:
                raise HTTPException(400, "Sucursal no válida")

        results = self.usr_repo.get_roles(
            None if is_superadmin else sucursal_id
        )

        return [
            {
                "role_name": r[0],
                "sucursal_name": r[1]
            }
            for r in results
        ]

    def create_user_with_assignments(self, data: UserSucursalRoleCreateWithAssignments, current_user):
        context = current_user["context"]
        try:

            if context["is_superadmin"]:
            # El superadmin debe enviar la sucursal en el body
                if not data.sucursal_id:
                    raise HTTPException(400, "Superadmin debe especificar sucursal")
                sucursal_id = data.sucursal_id
            else:
                if not context["sucursal"]:
                    raise HTTPException(400, "Sucursal no válida")
                sucursal_id = context["sucursal"]["id"]
                
            #Validar sucursal
            sucursal = self.sucursal_service.get_sucursal(sucursal_id)
            if not sucursal:
                raise HTTPException(400, "Sucursal no válida")
            if not sucursal.is_active:
                raise HTTPException(400, "Sucursal no válida o inactiva")
            role= self.r_repo.get(data.role_id)
            # Validar que el rol exista
            role = self.r_repo.get(data.role_id)
            if not role:
                raise HTTPException(400, "Rol no válido")
            # Crear el usuario
            user = self.user_service.create_user(data.user)
            #Asignar Sucursal
            user_sucursal = self.user_sucursal_service.create_user_sucursal(
                UserSucursalCreate(
                    user_id=user.id,
                    sucursal_id=sucursal_id
                )
            )
            # Asignar Role
            self.create_usr(
                UserSucursalRoleCreate(
                    user_sucursal_id=user_sucursal.id, 
                    role_id=data.role_id
                )
            )
            self.session.commit()
            return user
        except ValueError as e:
            self.session.rollback()
            raise HTTPException(400, str(e))
        
    def update_user_with_assignments(self, user_sucursal_id: int, data, current_user):
        context = current_user["context"]

        try:
            # 1) Buscar la relación user_sucursal
            us = self.session.get(UserSucursal, user_sucursal_id)
            if not us:
                raise HTTPException(404, "UserSucursal no existe")

            # 2) Seguridad por sucursal (usuario normal SOLO su sucursal)
            if not context["is_superadmin"]:
                if not context.get("sucursal"):
                    raise HTTPException(400, "Sucursal no válida en contexto")
                if us.sucursal_id != context["sucursal"]["id"]:
                    raise HTTPException(403, "No puedes editar usuarios de otra sucursal")

            # 3) Obtener User real
            user = self.session.get(User, us.user_id)
            if not user:
                raise HTTPException(404, "Usuario no existe")

            # 4) Cambiar username / password (si vienen)
            if data.user:
                if data.user.username and data.user.username != user.username:
                    # validar unique username
                    exists = self.session.exec(
                        select(User).where(User.username == data.user.username)
                    ).first()
                    if exists:
                        raise HTTPException(400, f"El nombre de usuario {data.user.username} ya existe")
                    user.username = data.user.username

                if data.user.password:
                    user.hashed_password = hash_password(data.user.password)

            # 5) Cambiar is_active (en user_sucursal o user según tu regla)
            if data.is_active is not None:
                us.is_active = data.is_active

            # 6) Cambiar sucursal SOLO si es superadmin y viene sucursal_id
            if data.sucursal_id is not None:
                if not context["is_superadmin"]:
                    raise HTTPException(403, "Solo superadmin puede cambiar sucursal")

                sucursal = self.session.get(Sucursal, data.sucursal_id)
                if not sucursal or not sucursal.is_active:
                    raise HTTPException(400, "Sucursal no válida o inactiva")

                # evitar duplicado user_id + sucursal_id
                duplicate = self.session.exec(
                    select(UserSucursal).where(
                        (UserSucursal.user_id == us.user_id) &
                        (UserSucursal.sucursal_id == data.sucursal_id)
                    )
                ).first()
                if duplicate and duplicate.id != us.id:
                    raise HTTPException(400, "La relación usuario-sucursal ya existe")

                us.sucursal_id = data.sucursal_id

            # 7) Cambiar rol si viene role_id
            if data.role_id is not None:
                role = self.session.get(Role, data.role_id)
                if not role:
                    raise HTTPException(400, "Rol no válido")

                # Asumiendo 1 rol activo por user_sucursal:
                current_rel = self.session.exec(
                    select(UserSucursalRole).where(
                        (UserSucursalRole.user_sucursal_id == us.id) &
                        (UserSucursalRole.is_active == True)
                    )
                ).first()

                # si ya tiene rol y es el mismo, no hacer nada
                if current_rel and current_rel.role_id == data.role_id:
                    pass
                else:
                    # revocar rol actual
                    if current_rel:
                        current_rel.is_active = False
                        current_rel.revoked_at = datetime.utcnow()

                    # crear nueva asignación
                    new_rel = UserSucursalRole(
                        user_sucursal_id=us.id, # type: ignore
                        role_id=data.role_id,
                 
                        assigned_at=datetime.utcnow(),
                        is_active=True
                    )
                    self.session.add(new_rel)

            self.session.add(user)
            self.session.add(us)
            self.session.commit()

            return {"message": "Usuario actualizado con asignaciones exitosamente"}

        except HTTPException:
            self.session.rollback()
            raise
        except Exception as e:
            self.session.rollback()
            raise HTTPException(500, f"Error inesperado: {str(e)}")
        

        