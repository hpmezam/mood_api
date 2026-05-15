from typing import Optional

from sqlmodel import Session

from app.models.supplier import Supplier
from app.repositories.company_repository import CompanyRepository
from app.repositories.person_repository import PersonRepository
from app.repositories.supplier_repository import SupplierRepository
from app.repositories.supplier_supplier_type_repository import SupplierSupplierTypeRepository
from app.repositories.supplier_type_repository import SupplierTypeRepository
from app.schemas.supplier import SupplierCreate, SupplierUpdate


class SupplierService:
    """
    Servicio de negocio para la gestión de proveedores.
    """

    def __init__(self, db: Session):
        self.db = db
        self.repository = SupplierRepository(db)
        self.person_repository = PersonRepository(db)
        self.company_repository = CompanyRepository(db)
        self.supplier_type_repository = SupplierTypeRepository(db)
        self.supplier_supplier_type_repository = SupplierSupplierTypeRepository(db)

    def _validate_supplier_types(self, supplier_type_ids: list[int]) -> None:
        """
        Valida que todos los tipos enviados existan y estén activos.
        """
        for supplier_type_id in supplier_type_ids:
            supplier_type = self.supplier_type_repository.get(supplier_type_id)
            if not supplier_type:
                raise ValueError(f"El tipo de proveedor con id {supplier_type_id} no existe.")
            if not supplier_type.is_active:
                raise ValueError(f"El tipo de proveedor con id {supplier_type_id} está inactivo.")

    def _sync_supplier_types(self, supplier_id: int, supplier_type_ids: list[int]) -> None:
        """
        Sincroniza las asociaciones proveedor-tipo:
        elimina las actuales y crea las nuevas.
        """
        current_associations = self.supplier_supplier_type_repository.list_by_supplier(supplier_id)

        for assoc in current_associations:
            self.supplier_supplier_type_repository.delete(assoc)

        for supplier_type_id in supplier_type_ids:
            self.supplier_supplier_type_repository.create(supplier_id, supplier_type_id)

    def create_supplier(self, data: SupplierCreate) -> Supplier:
        """
        Crea un nuevo proveedor.

        Reglas:
        - Si es persona, la persona debe existir, estar activa y no estar ya asociada.
        - Si es empresa, la empresa debe existir, estar activa y no estar ya asociada.
        - Los tipos de proveedor enviados deben existir y estar activos.

        Args:
            data (SupplierCreate): datos del proveedor.

        Returns:
            Supplier: proveedor creado.

        Raises:
            ValueError: si incumple alguna regla de negocio.
        """
        if data.person_id:
            person = self.person_repository.get(data.person_id)
            if not person:
                raise ValueError("La persona asociada no existe.")
            if not person.is_active:
                raise ValueError("La persona asociada está inactiva.")

            existing_supplier = self.repository.get_by_person_id(data.person_id)
            if existing_supplier:
                raise ValueError("Esta persona ya tiene un proveedor asignado.")

        if data.company_id:
            company = self.company_repository.get(data.company_id)
            if not company:
                raise ValueError("La empresa asociada no existe.")
            if not company.is_active:
                raise ValueError("La empresa asociada está inactiva.")

            existing_supplier = self.repository.get_by_company(data.company_id)
            if existing_supplier:
                raise ValueError("Esta empresa ya tiene un proveedor asignado.")

        self._validate_supplier_types(data.supplier_type_ids)

        supplier = Supplier(
            person_id=data.person_id,
            company_id=data.company_id,
            supplier_code="TEMP",
            is_company=data.is_company,
            is_active=data.is_active,
        )

        created_supplier = self.repository.create(supplier)

        for supplier_type_id in data.supplier_type_ids:
            self.supplier_supplier_type_repository.create(created_supplier.id, supplier_type_id) # type: ignore

        return created_supplier

    def get_supplier(self, supplier_id: int) -> Optional[Supplier]:
        """
        Obtiene un proveedor por ID.
        """
        return self.repository.get(supplier_id)

    def list_all_suppliers(self) -> list[Supplier]:
        """
        Lista todos los proveedores.
        """
        return self.repository.list_all()

    def list_active_suppliers(self) -> list[Supplier]:
        """
        Lista únicamente proveedores activos.
        """
        return self.repository.list_active()

    def update_supplier(self, supplier_id: int, data: SupplierUpdate) -> Optional[Supplier]:
        """
        Actualiza un proveedor existente.

        Reglas:
        - El proveedor debe existir.
        - Si se reasigna persona o empresa, no puede estar ya asociada a otro proveedor.
        - Si se envían tipos, se reemplazan completamente las asociaciones actuales.

        Args:
            supplier_id (int): ID del proveedor.
            data (SupplierUpdate): cambios a aplicar.

        Returns:
            Optional[Supplier]: proveedor actualizado.

        Raises:
            ValueError: si incumple reglas de negocio.
        """
        existing_supplier = self.repository.get(supplier_id)
        if not existing_supplier:
            raise ValueError("El proveedor no existe.")

        if data.person_id is not None:
            person = self.person_repository.get(data.person_id)
            if not person:
                raise ValueError("La persona asociada no existe.")
            if not person.is_active:
                raise ValueError("La persona asociada está inactiva.")

            supplier_by_person = self.repository.get_by_person_id(data.person_id)
            if supplier_by_person and supplier_by_person.id != supplier_id:
                raise ValueError("Esta persona ya tiene un proveedor asignado.")

        if data.company_id is not None:
            company = self.company_repository.get(data.company_id)
            if not company:
                raise ValueError("La empresa asociada no existe.")
            if not company.is_active:
                raise ValueError("La empresa asociada está inactiva.")

            supplier_by_company = self.repository.get_by_company(data.company_id)
            if supplier_by_company and supplier_by_company.id != supplier_id:
                raise ValueError("Esta empresa ya tiene un proveedor asignado.")

        if data.supplier_type_ids is not None:
            self._validate_supplier_types(data.supplier_type_ids)

        updated_supplier = self.repository.update(supplier_id, data)
        if not updated_supplier:
            return None

        if data.supplier_type_ids is not None:
            self._sync_supplier_types(supplier_id, data.supplier_type_ids)

        return self.repository.get(supplier_id)

    def toggle_active_status(self, supplier_id: int) -> bool:
        """
        Alterna el estado activo/inactivo de un proveedor.

        Args:
            supplier_id (int): ID del proveedor.

        Returns:
            bool: nuevo estado activo.

        Raises:
            ValueError: si el proveedor no existe.
        """
        supplier = self.repository.get(supplier_id)
        if not supplier:
            raise ValueError("El proveedor no existe.")

        self.repository.toggle_active_status(supplier)
        return supplier.is_active

    def delete_supplier(self, supplier_id: int) -> dict:
        supplier = self.repository.get(supplier_id)
        if not supplier:
            raise ValueError("El proveedor no existe.")
    
        existing_purchases = self.repository.get_purchases_by_supplier_id(supplier_id)
        if existing_purchases:
            raise ValueError("No se puede eliminar el proveedor porque tiene compras asociadas.")
    
        existing_presentations = self.repository.get_supplier_product_presentations_by_supplier_id(supplier_id)
        if existing_presentations:
            raise ValueError(
                "No se puede eliminar el proveedor porque tiene presentaciones asociadas."
            )
    
        name = supplier.supplier_code
        self.repository.delete_supplier_types_by_supplier_id(supplier_id)
        self.repository.delete(supplier)
    
        return {
            "message": f"El proveedor {name} ha sido eliminado"
        }