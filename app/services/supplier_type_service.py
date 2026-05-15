from typing import List, Optional

from sqlmodel import Session

from app.models.supplier_type import SupplierType
from app.repositories.supplier_type_repository import SupplierTypeRepository
from app.schemas.supplier_type import SupplierTypeCreate, SupplierTypeUpdate


class SupplierTypeService:
    """
    Servicio de negocio para la gestión de tipos de proveedor.

    Centraliza validaciones funcionales y coordinación con el repositorio.
    """

    def __init__(self, db: Session):
        self.repository = SupplierTypeRepository(db)

    def create_supplier_type(self, data: SupplierTypeCreate) -> SupplierType:
        """
        Crea un nuevo tipo de proveedor.

        Reglas:
        - No puede existir otro tipo de proveedor con el mismo nombre.

        Args:
            data (SupplierTypeCreate): datos del tipo de proveedor.

        Returns:
            SupplierType: entidad creada.

        Raises:
            ValueError: si ya existe otro tipo con el mismo nombre.
        """
        existing_supplier_type = self.repository.get_by_name(data.name)
        if existing_supplier_type:
            raise ValueError("Ya existe un tipo de proveedor con ese nombre.")

        return self.repository.create(data)

    def get_supplier_type(self, supplier_type_id: int) -> Optional[SupplierType]:
        """
        Obtiene un tipo de proveedor por ID.

        Args:
            supplier_type_id (int): ID del tipo.

        Returns:
            Optional[SupplierType]: entidad encontrada o None.
        """
        return self.repository.get(supplier_type_id)

    def list_active_supplier_types(self) -> List[SupplierType]:
        """
        Lista únicamente los tipos de proveedor activos.

        Returns:
            List[SupplierType]: tipos activos.
        """
        return self.repository.list_active()

    def list_all_supplier_types(self) -> List[SupplierType]:
        """
        Lista todos los tipos de proveedor.

        Returns:
            List[SupplierType]: listado completo.
        """
        return self.repository.list_all()

    def update_supplier_type(self, supplier_type_id: int, data: SupplierTypeUpdate) -> Optional[SupplierType]:
        """
        Actualiza un tipo de proveedor existente.

        Reglas:
        - El registro debe existir.
        - Si se actualiza el nombre, no puede repetirse en otro registro.

        Args:
            supplier_type_id (int): ID del tipo.
            data (SupplierTypeUpdate): cambios a aplicar.

        Returns:
            Optional[SupplierType]: entidad actualizada.

        Raises:
            ValueError: si el tipo no existe o si el nombre ya está en uso.
        """
        existing = self.repository.get(supplier_type_id)
        if not existing:
            raise ValueError("El tipo de proveedor no existe.")

        if data.name:
            existing_supplier_type = self.repository.get_by_name(data.name)
            if existing_supplier_type and existing_supplier_type.id != supplier_type_id:
                raise ValueError("Ya existe un tipo de proveedor con ese nombre.")

        return self.repository.update(supplier_type_id, data)

    def toggle_active_status(self, supplier_type_id: int) -> bool:
        """
        Alterna el estado activo/inactivo de un tipo de proveedor.

        Args:
            supplier_type_id (int): ID del tipo.

        Returns:
            bool: nuevo estado activo.

        Raises:
            ValueError: si el tipo de proveedor no existe.
        """
        supplier_type = self.repository.get(supplier_type_id)
        if not supplier_type:
            raise ValueError("El tipo de proveedor no existe.")

        return self.repository.toggle_active_status(supplier_type)

    def delete_supplier_type(self, supplier_type_id: int) -> dict:
        """
        Elimina un tipo de proveedor por su ID.

        Reglas:
        - El tipo de proveedor debe existir.
        - No se puede eliminar si tiene proveedores asociados.

        Args:
            supplier_type_id (int): ID del tipo de proveedor.

        Returns:
            dict: mensaje de confirmación.

        Raises:
            ValueError: si el tipo no existe o no puede eliminarse.
        """
        supplier_type = self.repository.get(supplier_type_id)
        if not supplier_type:
            raise ValueError("El tipo de proveedor no existe.")

        if supplier_type.suppliers_assoc and len(supplier_type.suppliers_assoc) > 0:
            raise ValueError("No se puede eliminar porque tiene proveedores asociados.")

        name = supplier_type.name
        self.repository.delete(supplier_type)

        return {
            "message": f"El tipo de proveedor {name} ha sido eliminado"
        }