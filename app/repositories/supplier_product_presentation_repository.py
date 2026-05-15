from typing import Optional

from sqlmodel import Session, select
from sqlalchemy.orm import selectinload

from app.models.supplier_product_presentation import SupplierProductPresentation
from app.models.product_presentation import ProductPresentation
from app.models.supplier import Supplier
from app.models.supplier_product_presentation_component import SupplierProductPresentationComponent
from app.models.purchase_item import PurchaseItem


class SupplierProductPresentationRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, obj: SupplierProductPresentation) -> SupplierProductPresentation:
        self.db.add(obj)
        return obj

    def save(self, obj: SupplierProductPresentation) -> SupplierProductPresentation:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get(self, spp_id: int) -> Optional[SupplierProductPresentation]:
        stmt = (
            select(SupplierProductPresentation)
            .options(
                selectinload(SupplierProductPresentation.supplier).selectinload(Supplier.company),  # type: ignore
                selectinload(SupplierProductPresentation.supplier).selectinload(Supplier.person),   # type: ignore
                selectinload(SupplierProductPresentation.product_presentation).selectinload(ProductPresentation.product),  # type: ignore
                selectinload(SupplierProductPresentation.components) # type: ignore
                .selectinload(SupplierProductPresentationComponent.product_presentation) # type: ignore
                .selectinload(ProductPresentation.product),  # type: ignore
            )
            .where(SupplierProductPresentation.id == spp_id)
        )
        return self.db.exec(stmt).first()

    def get_simple_by_unique(
        self,
        supplier_id: int,
        product_presentation_id: int
    ) -> Optional[SupplierProductPresentation]:
        stmt = select(SupplierProductPresentation).where(
            SupplierProductPresentation.supplier_id == supplier_id,
            SupplierProductPresentation.product_presentation_id == product_presentation_id,
            SupplierProductPresentation.is_mixed == False,  # type: ignore
        )
        return self.db.exec(stmt).first()

    def list_all(self) -> list[SupplierProductPresentation]:
        stmt = (
            select(SupplierProductPresentation)
            .options(
                selectinload(SupplierProductPresentation.supplier).selectinload(Supplier.company),  # type: ignore
                selectinload(SupplierProductPresentation.supplier).selectinload(Supplier.person),   # type: ignore
                selectinload(SupplierProductPresentation.product_presentation).selectinload(ProductPresentation.product),  # type: ignore
                selectinload(SupplierProductPresentation.components) # type: ignore
                .selectinload(SupplierProductPresentationComponent.product_presentation) # type: ignore
                .selectinload(ProductPresentation.product),  # type: ignore
            )
            .order_by(SupplierProductPresentation.id.desc())  # type: ignore
        )
        return list(self.db.exec(stmt).all())

    def list_by_supplier(
        self,
        supplier_id: int,
        only_active: bool = False
    ) -> list[SupplierProductPresentation]:
        stmt = (
            select(SupplierProductPresentation)
            .options(
                selectinload(SupplierProductPresentation.supplier).selectinload(Supplier.company),  # type: ignore
                selectinload(SupplierProductPresentation.supplier).selectinload(Supplier.person),   # type: ignore
                selectinload(SupplierProductPresentation.product_presentation).selectinload(ProductPresentation.product),  # type: ignore
                selectinload(SupplierProductPresentation.components) # type: ignore
                .selectinload(SupplierProductPresentationComponent.product_presentation) # type: ignore
                .selectinload(ProductPresentation.product),  # type: ignore
            )
            .where(SupplierProductPresentation.supplier_id == supplier_id)
            .order_by(SupplierProductPresentation.id.desc())  # type: ignore
        )

        if only_active:
            stmt = stmt.where(SupplierProductPresentation.is_active == True)  # type: ignore

        return list(self.db.exec(stmt).all())

    def list_purchase_options_by_supplier(
        self,
        supplier_id: int
    ) -> list[SupplierProductPresentation]:
        stmt = (
            select(SupplierProductPresentation)
            .options(
                selectinload(SupplierProductPresentation.product_presentation).selectinload(ProductPresentation.product),  # type: ignore
                selectinload(SupplierProductPresentation.components) # type: ignore
                .selectinload(SupplierProductPresentationComponent.product_presentation) # type: ignore
                .selectinload(ProductPresentation.product),  # type: ignore
            )
            .where(
                SupplierProductPresentation.supplier_id == supplier_id,
                SupplierProductPresentation.is_active == True,  # type: ignore
            )
            .order_by(SupplierProductPresentation.id.desc())  # type: ignore
        )
        return list(self.db.exec(stmt).all())
    
    def has_components(self, spp_id: int) -> bool:
        stmt = select(SupplierProductPresentationComponent).where(
            SupplierProductPresentationComponent.supplier_product_presentation_id == spp_id
        )
        return self.db.exec(stmt).first() is not None

    def delete(self, obj: SupplierProductPresentation) -> None:
        self.db.delete(obj)
        self.db.commit()
        
    def has_purchase_items(self, spp_id: int) -> bool:
        stmt = select(PurchaseItem).where(
            PurchaseItem.supplier_product_presentation_id == spp_id  # type: ignore
        )
        return self.db.exec(stmt).first() is not None

    def delete_components_by_spp_id(self, spp_id: int) -> None:
        components = self.get_components_by_spp_id(spp_id)
        for comp in components:
            self.db.delete(comp)
        self.db.flush()
        
    def get_components_by_spp_id(
        self,
        spp_id: int
    ) -> list[SupplierProductPresentationComponent]:
        stmt = select(SupplierProductPresentationComponent).where(
            SupplierProductPresentationComponent.supplier_product_presentation_id == spp_id
        )
        return list(self.db.exec(stmt).all())