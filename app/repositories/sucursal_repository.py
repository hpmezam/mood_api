from typing import Optional

from sqlmodel import Session, select
from sqlalchemy.orm import selectinload

from app.models.sucursal import Sucursal
from app.schemas.sucursal import SucursalCreate, SucursalUpdate


class SucursalRepository:
    """
    Repositorio de acceso a datos para la entidad Sucursal.

    Responsabilidad:
    - Interactuar directamente con la base de datos
    - Ejecutar operaciones CRUD básicas
    - Gestionar consultas simples y carga de relaciones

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
    # Crear sucursal
    # ------------------------------------------------------------------
    def create(self, sucursal: Sucursal) -> Sucursal:
        """
        Persiste una nueva sucursal en la base de datos.

        Args:
            data (SucursalCreate): datos de la sucursal

        Returns:
            Sucursal: sucursal creada
        """
        self.db.add(sucursal)
        self.db.flush()
        self.db.refresh(sucursal)
        return sucursal

    # ------------------------------------------------------------------
    # Obtener sucursal por ID
    # ------------------------------------------------------------------
    def get(self, id: int) -> Optional[Sucursal]:
        """
        Obtiene una sucursal por su ID.

        Args:
            id (int)

        Returns:
            Optional[Sucursal]: sucursal encontrada o None
        """
        return self.db.get(Sucursal, id)

    # ------------------------------------------------------------------
    # Listar todas las sucursales
    # ------------------------------------------------------------------
    def list_all(self) -> list[Sucursal]:
        """
        Retorna todas las sucursales registradas.

        Incluye carga anticipada (eager loading) de la relación owner
        para evitar consultas adicionales (N+1).

        Returns:
            list[Sucursal]
        """
        statement = select(Sucursal).options(selectinload(Sucursal.owner)) #type: ignore
        return list(self.db.exec(statement).all())

    # ------------------------------------------------------------------
    # Actualizar sucursal (partial update)
    # ------------------------------------------------------------------
    def update(self, sucursal_id: int, data: SucursalUpdate) -> Optional[Sucursal]:
        """
        Actualiza los campos de una sucursal existente.

        Solo se modifican los campos enviados.

        Args:
            sucursal_id (int)
            data (SucursalUpdate)

        Returns:
            Optional[Sucursal]: sucursal actualizada o None si no existe
        """
        sucursal = self.get(sucursal_id)
        if not sucursal:
            return None

        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(sucursal, key, value)

        self.db.add(sucursal)
        self.db.commit()
        self.db.refresh(sucursal)
        return sucursal

    # ------------------------------------------------------------------
    # Activar sucursal
    # ------------------------------------------------------------------
    def activate_sucursal(self, sucursal_id: int) -> Optional[Sucursal]:
        """
        Activa una sucursal.

        Args:
            sucursal_id (int)

        Returns:
            Optional[Sucursal]
        """
        sucursal = self.get(sucursal_id)
        if not sucursal:
            return None

        sucursal.is_active = True
        self.db.add(sucursal)
        self.db.commit()
        self.db.refresh(sucursal)
        return sucursal

    # ------------------------------------------------------------------
    # Desactivar sucursal
    # ------------------------------------------------------------------
    def deactivate_sucursal(self, sucursal_id: int) -> Optional[Sucursal]:
        """
        Desactiva una sucursal (borrado lógico).

        Args:
            sucursal_id (int)

        Returns:
            Optional[Sucursal]
        """
        sucursal = self.get(sucursal_id)
        if not sucursal:
            return None

        sucursal.is_active = False
        self.db.add(sucursal)
        self.db.commit()
        self.db.refresh(sucursal)
        return sucursal

    # ------------------------------------------------------------------
    # Alternar estado activo/inactivo
    # ------------------------------------------------------------------
    def toggle_sucursal_status(self, sucursal: Sucursal) -> None:
        """
        Alterna el estado activo/inactivo de la sucursal.

        Args:
            sucursal (Sucursal)
        """
        sucursal.is_active = not sucursal.is_active
        self.db.commit()
        self.db.refresh(sucursal)

    # ------------------------------------------------------------------
    # Listar sucursales activas
    # ------------------------------------------------------------------
    def list_active(self) -> list[Sucursal]:
        """
        Retorna únicamente las sucursales activas.

        Returns:
            list[Sucursal]
        """
        statement = select(Sucursal).where(Sucursal.is_active == True)
        return list(self.db.exec(statement).all())

    # ------------------------------------------------------------------
    # Listar sucursales inactivas
    # ------------------------------------------------------------------
    def list_inactive(self) -> list[Sucursal]:
        """
        Retorna únicamente las sucursales inactivas.

        Returns:
            list[Sucursal]
        """
        statement = select(Sucursal).where(Sucursal.is_active == False)
        return list(self.db.exec(statement).all())

    # ------------------------------------------------------------------
    # Eliminar sucursal
    # ------------------------------------------------------------------
    def delete(self, sucursal: Sucursal) -> None:
        """
        Elimina físicamente una sucursal de la base de datos.

        Nota:
        - Las validaciones deben realizarse en la capa Service
        - Este método no valida dependencias

        Args:
            sucursal (Sucursal)
        """
        self.db.delete(sucursal)
        self.db.commit()
        
    def get_by_name(self, name: str) -> Optional[Sucursal]:
        return self.db.exec(
            select(Sucursal).where(Sucursal.name == name)
        ).first()
