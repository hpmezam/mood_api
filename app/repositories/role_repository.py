from typing import Optional, List

from sqlmodel import Session, select

from app.models.role import Role
from app.models.role_permission import RolePermission
from app.models.user_sucursal_role import UserSucursalRole
from app.schemas.role import (
    RoleCreate, 
    RoleUpdate, 
    RoleReadWithRelations
)

class RoleRepository:
    """
    Repositorio de acceso a datos para la entidad Role.

    Responsabilidad:
    - Interactuar directamente con la base de datos
    - Ejecutar operaciones CRUD sobre roles
    - Gestionar relaciones Role ↔ Permissions y Role ↔ UserSucursal
    - NO contiene reglas de negocio

    Notas de diseño:
    - Las validaciones se realizan en la capa Service
    - No lanza excepciones de negocio
    - Devuelve entidades o valores simples (bool / None)
    """
    
    def __init__(self, db:Session):
        """
        Inicializa el repositorio con una sesión de base de datos.

        Args:
            db (Session): sesión activa de SQLModel
        """
        self.db = db
   
    # ------------------------------------------------------------------
    # Crear rol
    # ------------------------------------------------------------------    
    def create(self, data: RoleCreate) -> Role:
        """
        Persiste un nuevo rol en la base de datos.

        Args:
            data (RoleCreate): datos del rol

        Returns:
            Role: rol creado
        """
        role = Role(**data.model_dump(exclude_unset=True))
        self.db.add(role)
        self.db.commit()
        self.db.refresh(role)
        return role
    
    # ------------------------------------------------------------------
    # Obtener rol por ID
    # ------------------------------------------------------------------
    def get(self, role_id: int) -> Optional[Role]:
        """
        Obtiene un rol por su ID.

        Args:
            role_id (int): ID del rol

        Returns:
            Optional[Role]: rol encontrado o None
        """
        return self.db.get(Role, role_id)
    
    # ------------------------------------------------------------------
    # Obtener rol por nombre
    # ------------------------------------------------------------------
    def get_by_name(self, name: str) -> Optional[Role]:
        """
        Obtiene un rol por su nombre.

        Args:
            name (str): nombre del rol

        Returns:
            Optional[Role]: rol encontrado o None
        """
        statement = select(Role).where(Role.name == name)
        return self.db.exec(statement).first()
        
    # ------------------------------------------------------------------
    # Listar todos los roles
    # ------------------------------------------------------------------
    def list_all(self) -> List[Role]:
        """
        Retorna todos los roles registrados.

        Returns:
            list[Role]: lista completa de roles
        """
        return list(self.db.exec(select(Role)).all())
    
    # ------------------------------------------------------------------
    # Alternar estado activo/inactivo del rol
    # ------------------------------------------------------------------
    def list_enabled(self) -> list[Role]:
        """
        Retorna únicamente los roles activos.
        
        Returns:
            list[Role]: roles con is_active = True
        """
        return list(
            self.db.exec(
                select(Role).where(Role.is_active == True)
            ).all()
        )
    
    # ------------------------------------------------------------------
    # Listar roles con relaciones
    # ------------------------------------------------------------------
    def list_all_with_relations(self) -> List[RoleReadWithRelations]:
        """
        Retorna todos los roles incluyendo sus relaciones
        (permisos y usuarios asociados).

        Returns:
            list[RoleReadWithRelations]: roles con relaciones
        """
        roles = self.list_all()
        return [RoleReadWithRelations.from_orm(role) for role in roles]
    
    # ------------------------------------------------------------------
    # Obtener rol con relaciones
    # ------------------------------------------------------------------
    def get_with_relations(self, role_id: int) -> Optional[RoleReadWithRelations]:
        """
        Obtiene un rol con sus relaciones cargadas.

        Args:
            role_id (int): ID del rol

        Returns:
            Optional[RoleReadWithRelations]: rol con relaciones o None
        """
        role = self.get(role_id)
        if not role:
            return None

        return RoleReadWithRelations.from_orm(role)
    
    # ------------------------------------------------------------------
    # Actualizar rol
    # ------------------------------------------------------------------
    def update(self, role_id: int, data: RoleUpdate) -> Optional[Role]:
        """
        Actualiza parcialmente un rol existente.

        Solo se actualizan los campos enviados.

        Args:
            role_id (int): ID del rol
            data (RoleUpdate): datos a actualizar

        Returns:
            Optional[Role]: rol actualizado o None si no existe
        """
        role = self.get(role_id)
        if not role:
            return None

        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(role, key, value)

        self.db.add(role)
        self.db.commit()
        self.db.refresh(role)
        return role
    
    # ------------------------------------------------------------------
    # Eliminar rol
    # ------------------------------------------------------------------
    def delete(self, role_id: int) -> bool:
        """
        Elimina físicamente un rol de la base de datos.

        Nota:
        - Se recomienda validar dependencias antes de llamar
          a este método desde la capa Service.

        Args:
            role_id (int): ID del rol

        Returns:
            bool: True si se eliminó, False si no existe
        """
        role = self.get(role_id)
        if not role:
            return False

        self.db.delete(role)
        self.db.commit()
        return True

    # ------------------------------------------------------------------
    # Verificar relaciones del rol
    # ------------------------------------------------------------------
    def has_relations(self, role_id: int) -> bool:
        """
        Verifica si un rol tiene relaciones activas
        (usuarios asignados o permisos asociados).

        Se utiliza normalmente para prevenir eliminaciones.

        Args:
            role_id (int): ID del rol

        Returns:
            bool: True si tiene relaciones, False si no
        """
        stmt = (
            select(Role.id)
            .join(
                UserSucursalRole,
                UserSucursalRole.role_id == Role.id, # type: ignore
                isouter=True
            )
            .join(
                RolePermission,
                RolePermission.role_id == Role.id,   # type: ignore
                isouter=True
            )
            .where(
                Role.id == role_id,
                (
                    UserSucursalRole.id.is_not(None) # type: ignore
                    | RolePermission.id.is_not(None) # type: ignore
                )
            )
        )

        return self.db.exec(stmt).first() is not None

    # ------------------------------------------------------------------
    # Alternar estado activo/inactivo del rol
    # ------------------------------------------------------------------
    def toggle_role_status(self, role: Role) -> None:
        """
        Alterna el estado activo/inactivo de un rol.

        Args:
            role (Role): instancia del rol
        """
        role.is_active = not role.is_active
        self.db.commit()
        self.db.refresh(role)