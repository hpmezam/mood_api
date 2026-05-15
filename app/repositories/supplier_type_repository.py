from typing import List, Optional

from sqlmodel import Session, select

from app.models.supplier_type import SupplierType
from app.schemas.supplier_type import SupplierTypeCreate, SupplierTypeUpdate


class SupplierTypeRepository:
    """
    Repositorio para operaciones CRUD sobre la entidad SupplierType.
    """

    def __init__(self, db: Session):
        self.db = db

    def create(self, supplier_type: SupplierTypeCreate) -> SupplierType:
        """
        Crea y persiste un nuevo tipo de proveedor.

        Args:
            supplier_type (SupplierTypeCreate): datos del nuevo tipo.

        Returns:
            SupplierType: tipo de proveedor creado.
        """
        entity = SupplierType(**supplier_type.model_dump(exclude_unset=True))
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def get(self, supplier_type_id: int) -> Optional[SupplierType]:
        """
        Obtiene un tipo de proveedor por su ID.

        Args:
            supplier_type_id (int): identificador del tipo.

        Returns:
            Optional[SupplierType]: entidad encontrada o None.
        """
        return self.db.get(SupplierType, supplier_type_id)

    def get_by_name(self, name: str) -> Optional[SupplierType]:
        """
        Busca un tipo de proveedor por nombre exacto.

        Args:
            name (str): nombre a buscar.

        Returns:
            Optional[SupplierType]: entidad encontrada o None.
        """
        statement = select(SupplierType).where(SupplierType.name == name)
        return self.db.exec(statement).first()

    def list_all(self) -> List[SupplierType]:
        """
        Lista todos los tipos de proveedor.

        Returns:
            List[SupplierType]: listado completo.
        """
        statement = select(SupplierType)
        return list(self.db.exec(statement).all())

    def list_active(self) -> List[SupplierType]:
        """
        Lista únicamente los tipos de proveedor activos.

        Returns:
            List[SupplierType]: listado de tipos activos.
        """
        statement = select(SupplierType).where(SupplierType.is_active == True)
        return list(self.db.exec(statement).all())

    def update(self, supplier_type_id: int, data: SupplierTypeUpdate) -> Optional[SupplierType]:
        """
        Actualiza parcialmente un tipo de proveedor existente.

        Args:
            supplier_type_id (int): ID del tipo a actualizar.
            data (SupplierTypeUpdate): cambios a aplicar.

        Returns:
            Optional[SupplierType]: entidad actualizada o None si no existe.
        """
        supplier_type = self.get(supplier_type_id)
        if not supplier_type:
            return None

        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(supplier_type, key, value)

        self.db.add(supplier_type)
        self.db.commit()
        self.db.refresh(supplier_type)
        return supplier_type

    def toggle_active_status(self, supplier_type: SupplierType) -> bool:
        """
        Alterna el estado activo/inactivo del tipo de proveedor.

        Args:
            supplier_type (SupplierType): entidad a modificar.

        Returns:
            bool: nuevo estado activo.
        """
        supplier_type.is_active = not supplier_type.is_active
        self.db.add(supplier_type)
        self.db.commit()
        self.db.refresh(supplier_type)
        return supplier_type.is_active

    def delete(self, supplier_type: SupplierType) -> None:
        """
        Elimina un tipo de proveedor existente.

        Args:
            supplier_type (SupplierType): entidad a eliminar.

        Returns:
            None
        """
        self.db.delete(supplier_type)
        self.db.commit()