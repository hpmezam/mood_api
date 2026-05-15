from typing import Optional

from sqlmodel import Session, select
from sqlalchemy.orm import selectinload

from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate


class UserRepository:
    """
    Repositorio de acceso a datos para la entidad User.

    Responsabilidad:
    - Interactuar directamente con la base de datos
    - Ejecutar operaciones CRUD básicas
    - Resolver consultas simples y cargas de relaciones

    Notas de diseño:
    - No contiene reglas de negocio
    - Las validaciones deben realizarse en la capa Service
    - Solo maneja persistencia y recuperación de datos
    """

    def __init__(self, db: Session):
        """
        Inicializa el repositorio con una sesión de base de datos.

        Args:
            db (Session): sesión activa de SQLModel
        """
        self.db = db

    # ------------------------------------------------------------------
    # Crear usuario
    # ------------------------------------------------------------------
    def create(self, data: UserCreate) -> User:
        """
        Persiste un nuevo usuario en la base de datos.

        Args:
            data (UserCreate): datos del usuario

        Returns:
            User: usuario creado
        """
        user = User(**data.model_dump(exclude_unset=True))
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    # ------------------------------------------------------------------
    # Obtener por ID
    # ------------------------------------------------------------------
    def get(self, user_id: int) -> Optional[User]:
        """
        Obtiene un usuario por su ID.

        Args:
            user_id (int)

        Returns:
            Optional[User]: usuario encontrado o None
        """
        return self.db.get(User, user_id)

    # ------------------------------------------------------------------
    # Listar todos los usuarios
    # ------------------------------------------------------------------
    def list_all(self) -> list[User]:
        """
        Retorna todos los usuarios registrados.

        Returns:
            list[User]
        """
        return list(self.db.exec(select(User)).all())

    # ------------------------------------------------------------------
    # Actualizar usuario (partial update)
    # ------------------------------------------------------------------
    def update(self, user_id: int, data: UserUpdate) -> Optional[User]:
        """
        Actualiza los campos de un usuario existente.

        Solo se modifican los campos enviados.

        Args:
            user_id (int)
            data (UserUpdate)

        Returns:
            Optional[User]: usuario actualizado o None si no existe
        """
        user = self.get(user_id)
        if not user:
            return None

        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(user, key, value)

        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    # ------------------------------------------------------------------
    # Eliminar usuario
    # ------------------------------------------------------------------
    def delete(self, user_id: int) -> bool:
        """
        Elimina físicamente un usuario de la base de datos.

        Args:
            user_id (int)

        Returns:
            bool: True si se eliminó, False si no existe
        """
        user = self.get(user_id)
        if not user:
            return False

        self.db.delete(user)
        self.db.commit()
        return True

    # ------------------------------------------------------------------
    # Activar usuario
    # ------------------------------------------------------------------
    def activate_user(self, user_id: int) -> Optional[User]:
        """
        Activa un usuario.

        Args:
            user_id (int)

        Returns:
            Optional[User]
        """
        user = self.get(user_id)
        if not user:
            return None

        user.is_active = True
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    # ------------------------------------------------------------------
    # Desactivar usuario
    # ------------------------------------------------------------------
    def deactivate_user(self, user_id: int) -> Optional[User]:
        """
        Desactiva un usuario (borrado lógico).

        Args:
            user_id (int)

        Returns:
            Optional[User]
        """
        user = self.get(user_id)
        if not user:
            return None

        user.is_active = False
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    # ------------------------------------------------------------------
    # Alternar estado activo/inactivo
    # ------------------------------------------------------------------
    def toggle_active(self, user: User) -> User:
        """
        Alterna el estado activo/inactivo de un usuario.

        Args:
            user (User)

        Returns:
            User
        """
        user.is_active = not user.is_active
        self.db.commit()
        self.db.refresh(user)
        return user

    # ------------------------------------------------------------------
    # Buscar por username
    # ------------------------------------------------------------------
    def get_by_username(self, username: str) -> Optional[User]:
        """
        Obtiene un usuario por su nombre de usuario.

        Args:
            username (str)

        Returns:
            Optional[User]
        """
        statement = select(User).where(User.username == username)
        return self.db.exec(statement).first()

    # ------------------------------------------------------------------
    # Obtener usuario con relación Person (eager loading)
    # ------------------------------------------------------------------
    def get_with_person(self, user_id: int) -> User | None:
        """
        Obtiene un usuario cargando de forma anticipada la relación Person.

        Evita consultas adicionales (N+1 problem).

        Args:
            user_id (int)

        Returns:
            Optional[User]
        """
        statement = (
            select(User)
            .where(User.id == user_id)
            .options(selectinload(User.person)) # type: ignore
        )
        return self.db.exec(statement).first()
    

    def get_by_username(self, username: str) -> Optional[User]:
        return self.db.exec(
            select(User).where(User.username == username)
        ).first()

    def get_by_person_id(self, person_id: int) -> Optional[User]:
        return self.db.exec(
            select(User).where(User.person_id == person_id)
        ).first()
        
    def save(self, user: User) -> User:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
