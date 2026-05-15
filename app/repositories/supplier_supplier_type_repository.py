from typing import List, Optional

from sqlmodel import Session, select

from app.models.supplier_supplier_type import SupplierSupplierType


class SupplierSupplierTypeRepository:
    """
    Repositorio para gestionar asociaciones entre proveedores y tipos de proveedor.
    """

    def __init__(self, db: Session):
        self.db = db

    def create(self, supplier_id: int, supplier_type_id: int) -> SupplierSupplierType:
        """
        Crea una nueva asociación entre un proveedor y un tipo de proveedor.

        Args:
            supplier_id (int): ID del proveedor.
            supplier_type_id (int): ID del tipo de proveedor.

        Returns:
            SupplierSupplierType: asociación creada.
        """
        association = SupplierSupplierType(
            supplier_id=supplier_id,
            supplier_type_id=supplier_type_id
        )
        self.db.add(association)
        self.db.commit()
        self.db.refresh(association)
        return association

    def get(self, supplier_id: int, supplier_type_id: int) -> Optional[SupplierSupplierType]:
        """
        Obtiene una asociación por la combinación proveedor-tipo.

        Args:
            supplier_id (int): ID del proveedor.
            supplier_type_id (int): ID del tipo.

        Returns:
            Optional[SupplierSupplierType]: asociación encontrada o None.
        """
        statement = (
            select(SupplierSupplierType)
            .where(SupplierSupplierType.supplier_id == supplier_id)
            .where(SupplierSupplierType.supplier_type_id == supplier_type_id)
        )
        return self.db.exec(statement).first()

    def get_by_id(self, association_id: int) -> Optional[SupplierSupplierType]:
        """
        Obtiene una asociación por su ID.

        Args:
            association_id (int): ID de la asociación.

        Returns:
            Optional[SupplierSupplierType]: asociación encontrada o None.
        """
        return self.db.get(SupplierSupplierType, association_id)

    def list_all(self) -> List[SupplierSupplierType]:
        """
        Lista todas las asociaciones proveedor-tipo.

        Returns:
            List[SupplierSupplierType]: listado completo.
        """
        statement = select(SupplierSupplierType)
        return list(self.db.exec(statement).all())

    def list_by_supplier(self, supplier_id: int) -> List[SupplierSupplierType]:
        """
        Lista asociaciones de un proveedor específico.

        Args:
            supplier_id (int): ID del proveedor.

        Returns:
            List[SupplierSupplierType]: asociaciones del proveedor.
        """
        statement = select(SupplierSupplierType).where(
            SupplierSupplierType.supplier_id == supplier_id
        )
        return list(self.db.exec(statement).all())

    def list_by_supplier_type(self, supplier_type_id: int) -> List[SupplierSupplierType]:
        """
        Lista asociaciones de un tipo de proveedor específico.

        Args:
            supplier_type_id (int): ID del tipo de proveedor.

        Returns:
            List[SupplierSupplierType]: asociaciones del tipo.
        """
        statement = select(SupplierSupplierType).where(
            SupplierSupplierType.supplier_type_id == supplier_type_id
        )
        return list(self.db.exec(statement).all())

    def toggle_active_status(self, association: SupplierSupplierType) -> bool:
        """
        Alterna el estado activo/inactivo de una asociación.

        Args:
            association (SupplierSupplierType): entidad a modificar.

        Returns:
            bool: nuevo estado activo.
        """
        association.is_active = not association.is_active
        self.db.add(association)
        self.db.commit()
        self.db.refresh(association)
        return association.is_active

    def delete(self, association: SupplierSupplierType) -> None:
        """
        Elimina una asociación existente.

        Args:
            association (SupplierSupplierType): entidad a eliminar.

        Returns:
            None
        """
        self.db.delete(association)
        self.db.commit()