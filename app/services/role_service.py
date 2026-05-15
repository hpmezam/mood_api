from typing import List, Optional
from sqlmodel import Session, select
from app.repositories.role_repository import RoleRepository
from app.schemas.role import RoleCreate, RoleUpdate, RoleRead, RoleReadWithRelations
from app.models.role import Role
from sqlalchemy.exc import IntegrityError
class RoleService:
    """
    Servicio de negocio para la gestión de Roles.

    Este servicio centraliza todas las reglas de negocio relacionadas con
    los roles del sistema.

    Responsabilidades:
    - Validar datos antes de persistirlos
    - Garantizar unicidad de nombres de rol
    - Controlar eliminación segura de roles (verificando relaciones)
    - Permitir activación/desactivación lógica

    Decisiones de diseño:
    - Las validaciones se realizan aquí y no en el router
    - No se permite eliminar roles con usuarios o permisos asociados
    - Se prioriza el borrado lógico para mantener integridad histórica
    """

    def __init__(self, db: Session):
        """
        Inicializa el servicio con una sesión de base de datos.

        Args:
            db (Session): sesión activa de SQLModel
        """
        self.repository = RoleRepository(db)

    # ------------------------------------------------------------------
    # Crear rol
    # ------------------------------------------------------------------
    def create_role(self, data: RoleCreate) -> Role:
        """
        Crea un nuevo rol aplicando reglas de negocio.

        Reglas:
        - El nombre del rol debe ser único

        Args:
            data (RoleCreate): datos del rol a crear

        Returns:
            Role: rol creado

        Raises:
            ValueError: si el nombre ya existe o hay conflicto de datos
        """
        # Validar nombre único
        existing_role = self.repository.db.exec(
            select(Role).where(Role.name == data.name)
        ).first()
        if existing_role:
            raise ValueError(f"El rol con nombre '{data.name}' ya existe")

        role = self.repository.create(data)
        return role
    
    # ------------------------------------------------------------------
    # Listar roles
    # ------------------------------------------------------------------
    def list_roles(self) -> List[Role]:
        """
        Retorna todos los roles registrados.

        Returns:
            list[Role]: lista completa de roles
        """
        return self.repository.list_all()
    
    def list_roles_enabled(self) -> list[Role]:
        """
        Retorna únicamente los roles activos.
        
        Returns:
            list[Role]: roles activos
        """
        return self.repository.list_enabled()
    
    # ------------------------------------------------------------------
    # Listar roles con relaciones
    # ------------------------------------------------------------------
    def list_roles_with_relations(self) -> List[RoleReadWithRelations]:
        """
        Retorna todos los roles con sus relaciones cargadas
        (permisos y usuarios asociados).

        Returns:
            list[RoleReadWithRelations]: roles con relaciones
        """
        return self.repository.list_all_with_relations()
    
    # ------------------------------------------------------------------
    # Obtener rol
    # ------------------------------------------------------------------
    def get_role(self, role_id: int) -> Optional[Role]:
        """
        Obtiene un rol por su ID.

        Args:
            role_id (int): ID del rol

        Returns:
            Optional[Role]: rol encontrado o None
        """
        return self.repository.get(role_id)
    
    # ------------------------------------------------------------------
    # Obtener rol con relaciones
    # ------------------------------------------------------------------
    def get_role_with_relations(self, role_id: int) -> Optional[RoleReadWithRelations]:
        """
        Obtiene un rol con sus relaciones cargadas.

        Args:
            role_id (int): ID del rol

        Returns:
            Optional[RoleReadWithRelations]: rol con relaciones o None
        """
        return self.repository.get_with_relations(role_id)
    
    # ------------------------------------------------------------------
    # Actualizar rol
    # ------------------------------------------------------------------
    def update_role(self, role_id: int, data: RoleUpdate) -> Optional[Role]:
        """
        Actualiza un rol existente aplicando reglas de negocio.

        Reglas:
        - El nombre del rol debe seguir siendo único
        - Solo se actualizan los campos enviados

        Args:
            role_id (int): ID del rol
            data (RoleUpdate): datos a actualizar

        Returns:
            Optional[Role]: rol actualizado o None

        Raises:
            ValueError: si el rol no existe o hay conflicto de nombre
        """
        role = self.repository.get(role_id)
        if not role:
            raise ValueError("Rol no encontrado")

        # Validar nombre único si cambia
        if data.name and data.name != role.name:
            existing_role = self.repository.db.exec(
                select(Role).where(Role.name == data.name, Role.id != role_id)
            ).first()
            if existing_role:
                raise ValueError(f"El rol con nombre '{data.name}' ya existe")

        return self.repository.update(role_id, data)
    
    # ------------------------------------------------------------------
    # Eliminar rol
    # ------------------------------------------------------------------
    def delete_role(self, role_id: int) -> bool:
        """
        Elimina un rol del sistema.

        Restricciones:
        - No se permite eliminar roles con relaciones activas
          (usuarios o permisos asociados)

        Args:
            role_id (int): ID del rol

        Returns:
            bool: True si se eliminó, False si no existía

        Raises:
            ValueError: si el rol tiene relaciones activas
        """
        if self.repository.has_relations(role_id):
            raise ValueError(
                "No se puede eliminar el rol porque tiene relaciones con usuarios o permisos"
            )

        return self.repository.delete(role_id)

    # ------------------------------------------------------------------
    # Activar / Desactivar rol
    # ------------------------------------------------------------------
    def toggle_role_status(self, role_id: int) -> bool:
        """
        Alterna el estado activo/inactivo de un rol.

        Uso:
        - Deshabilitar roles sin eliminar registros
        - Mantener trazabilidad histórica

        Args:
            role_id (int): ID del rol

        Returns:
            bool: estado final del rol

        Raises:
            ValueError: si el rol no existe
        """
        role = self.repository.get(role_id)
        if not role:
            raise ValueError("Rol no encontrado")

        self.repository.toggle_role_status(role)
        return role.is_active