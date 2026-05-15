from sqlmodel import Session

from app.models.supplier import Supplier
from app.models.supplier_supplier_type import SupplierSupplierType
from app.repositories.supplier_repository import SupplierRepository
from app.repositories.supplier_supplier_type_repository import SupplierSupplierTypeRepository
from app.repositories.supplier_type_repository import SupplierTypeRepository


class SupplierSupplierTypeService:
    """
    Servicio de negocio para la gestión de asociaciones
    entre proveedores y tipos de proveedor.
    """

    def __init__(self, db: Session):
        self.repository = SupplierSupplierTypeRepository(db)
        self.supplier_repository = SupplierRepository(db)
        self.supplier_type_repository = SupplierTypeRepository(db)

    def assign_supplier_type(self, supplier_id: int, supplier_type_id: int) -> SupplierSupplierType:
        """
        Asocia un tipo de proveedor a un proveedor.

        Reglas:
        - El proveedor debe existir.
        - El tipo de proveedor debe existir y estar activo.
        - No puede existir una asociación duplicada.

        Args:
            supplier_id (int): ID del proveedor.
            supplier_type_id (int): ID del tipo de proveedor.

        Returns:
            SupplierSupplierType: asociación creada.

        Raises:
            ValueError: si incumple alguna regla de negocio.
        """
        supplier = self.supplier_repository.get(supplier_id)
        if not supplier:
            raise ValueError("El proveedor no existe.")

        supplier_type = self.supplier_type_repository.get(supplier_type_id)
        if not supplier_type:
            raise ValueError("El tipo de proveedor no existe.")

        if not supplier_type.is_active:
            raise ValueError("No se puede asociar un tipo de proveedor inactivo.")

        existing = self.repository.get(supplier_id, supplier_type_id)
        if existing:
            raise ValueError("La asociación entre proveedor y tipo de proveedor ya existe.")

        return self.repository.create(supplier_id, supplier_type_id)

    def list_supplier_types_for_supplier(self, supplier_id: int) -> list[SupplierSupplierType]:
        """
        Lista los tipos asociados a un proveedor.

        Args:
            supplier_id (int): ID del proveedor.

        Returns:
            list[SupplierSupplierType]: listado de asociaciones.
        """
        return self.repository.list_by_supplier(supplier_id)

    def list_all_associations(self) -> list[SupplierSupplierType]:
        """
        Lista todas las asociaciones proveedor-tipo.

        Returns:
            list[SupplierSupplierType]: listado completo.
        """
        return self.repository.list_all()

    def list_suppliers_for_supplier_type(self, supplier_type_id: int) -> list[SupplierSupplierType]:
        """
        Lista los proveedores asociados a un tipo de proveedor.

        Args:
            supplier_type_id (int): ID del tipo de proveedor.

        Returns:
            list[SupplierSupplierType]: listado de asociaciones.
        """
        return self.repository.list_by_supplier_type(supplier_type_id)

    def toggle_active_status(self, association_id: int) -> bool:
        """
        Alterna el estado activo/inactivo de una asociación.

        Args:
            association_id (int): ID de la asociación.

        Returns:
            bool: nuevo estado activo.

        Raises:
            ValueError: si la asociación no existe.
        """
        association = self.repository.get_by_id(association_id)
        if not association:
            raise ValueError("La asociación no existe.")

        return self.repository.toggle_active_status(association)

    def remove_supplier_type(self, association_id: int) -> dict:
        """
        Elimina una asociación entre proveedor y tipo de proveedor.

        Args:
            association_id (int): ID de la asociación.

        Returns:
            dict: mensaje de confirmación.

        Raises:
            ValueError: si la asociación no existe.
        """
        association = self.repository.get_by_id(association_id)
        if not association:
            raise ValueError("La asociación no existe.")

        supplier_name = None
        supplier_type_name = None

        if association.supplier:
            supplier_name = getattr(association.supplier, "supplier_code", None) or f"ID {association.supplier_id}"

        if association.supplier_type:
            supplier_type_name = association.supplier_type.name

        self.repository.delete(association)

        return {
            "message": (
                f"La asociación entre proveedor "
                f"{supplier_name or association.supplier_id} "
                f"y tipo {supplier_type_name or association.supplier_type_id} "
                f"ha sido eliminada"
            )
        }