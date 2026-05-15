from typing import Optional

from sqlmodel import Session, select

from app.models.purchase import Purchase
from app.models.supplier import Supplier
from app.models.supplier_supplier_type import SupplierSupplierType
from app.models.supplier_product_presentation import SupplierProductPresentation
from app.models.purchase_item import PurchaseItem

from app.schemas.supplier import SupplierUpdate


class SupplierRepository:
    """
    Repositorio para operaciones CRUD sobre Supplier.
    """

    def __init__(self, db: Session):
        self.db = db

    def create(self, supplier: Supplier) -> Supplier:
        """
        Persiste un nuevo proveedor y genera su código automáticamente.

        Args:
            supplier (Supplier): entidad a persistir.

        Returns:
            Supplier: proveedor creado.
        """
        self.db.add(supplier)
        self.db.commit()
        self.db.refresh(supplier)

        supplier.supplier_code = f"PROV-{supplier.id:05d}"
        self.db.add(supplier)
        self.db.commit()
        self.db.refresh(supplier)

        return supplier

    def get(self, supplier_id: int) -> Optional[Supplier]:
        """
        Obtiene un proveedor por su ID.
        """
        return self.db.get(Supplier, supplier_id)

    def list_all(self) -> list[Supplier]:
        """
        Lista todos los proveedores.
        """
        statement = select(Supplier)
        return list(self.db.exec(statement).all())

    def list_active(self) -> list[Supplier]:
        """
        Lista únicamente los proveedores activos.
        """
        statement = select(Supplier).where(Supplier.is_active == True)
        return list(self.db.exec(statement).all())

    def get_by_company(self, company_id: int) -> Optional[Supplier]:
        """
        Busca un proveedor por company_id.
        """
        statement = select(Supplier).where(Supplier.company_id == company_id)
        return self.db.exec(statement).first()

    def get_by_person_id(self, person_id: int) -> Optional[Supplier]:
        """
        Busca un proveedor por person_id.
        """
        statement = select(Supplier).where(Supplier.person_id == person_id)
        return self.db.exec(statement).first()

    def get_by_supplier_code(self, supplier_code: str) -> Optional[Supplier]:
        """
        Busca un proveedor por supplier_code.
        """
        statement = select(Supplier).where(Supplier.supplier_code == supplier_code)
        return self.db.exec(statement).first()

    def update(self, supplier_id: int, data: SupplierUpdate) -> Optional[Supplier]:
        """
        Actualiza parcialmente un proveedor.
        """
        supplier = self.get(supplier_id)
        if not supplier:
            return None

        update_data = data.model_dump(exclude_unset=True, exclude={"supplier_type_ids"})
        for key, value in update_data.items():
            setattr(supplier, key, value)

        self.db.add(supplier)
        self.db.commit()
        self.db.refresh(supplier)
        return supplier

    def toggle_active_status(self, supplier: Supplier) -> None:
        """
        Alterna el estado activo/inactivo del proveedor.
        """
        supplier.is_active = not supplier.is_active
        self.db.commit()
        self.db.refresh(supplier)

    def get_purchases_by_supplier_id(self, supplier_id: int) -> list[Purchase]:
        """
        Lista compras asociadas a un proveedor.
        """
        statement = select(Purchase).where(Purchase.supplier_id == supplier_id)
        return list(self.db.exec(statement).all())

    def delete(self, supplier: Supplier) -> None:
        """
        Elimina un proveedor existente.
        """
        self.db.delete(supplier)
        self.db.commit()
        
    def get_supplier_types_by_supplier_id(self, supplier_id: int) -> list[SupplierSupplierType]:
        statement = select(SupplierSupplierType).where(SupplierSupplierType.supplier_id == supplier_id)
        return list(self.db.exec(statement).all()) 
    
    def get_supplier_product_presentations_by_supplier_id(
        self,
        supplier_id: int
    ) -> list[SupplierProductPresentation]:
        statement = select(SupplierProductPresentation).where(
            SupplierProductPresentation.supplier_id == supplier_id
        )
        return list(self.db.exec(statement).all())
    
    def get_purchase_items_by_supplier_product_presentation_ids(
        self, spp_ids: list[int]
    ) -> list[PurchaseItem]:
        if not spp_ids:
            return []

        statement = select(PurchaseItem).where(
            PurchaseItem.supplier_product_presentation_id.in_(spp_ids) # type: ignore
        )
        return list(self.db.exec(statement).all())
    
    def delete_supplier_types_by_supplier_id(self, supplier_id: int) -> None:
        rows = self.get_supplier_types_by_supplier_id(supplier_id)
        for row in rows:
            self.db.delete(row)
        self.db.flush()

    def delete_supplier_product_presentations_by_supplier_id(self, supplier_id: int) -> None:
        spps = self.get_supplier_product_presentations_by_supplier_id(supplier_id)

        for spp in spps:
            # borrar componentes del spp
            for comp in list(spp.components or []):
                self.db.delete(comp)
            self.db.flush()
            self.db.delete(spp)

        self.db.flush()
        