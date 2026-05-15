from typing import Optional
from sqlalchemy import or_

from sqlmodel import Session, select, func

from app.models.product_presentation import ProductPresentation
from app.models.product import Product
from app.models.product_stock import ProductStock
from app.schemas.product_presentation import (
    ProductPresentationCreate,
    ProductPresentationUpdate,
)
from app.utils.product import ProductType


class ProductPresentationRepository:
    """
    Repositorio para operaciones CRUD sobre ProductPresentation.
    """

    def __init__(self, db: Session):
        self.db = db

    def create(self, presentation_create: ProductPresentationCreate) -> ProductPresentation:
        presentation = ProductPresentation(**presentation_create.model_dump())
        self.db.add(presentation)
        self.db.commit()
        self.db.refresh(presentation)
        return presentation

    def get(self, presentation_id: int) -> Optional[ProductPresentation]:
        return self.db.get(ProductPresentation, presentation_id)
    
    
    def get_by_ids(self, ids: list[int]):
        if not ids:
            return []
    
        stmt = select(ProductPresentation).where(
            ProductPresentation.id.in_(ids)
        )
        return self.db.exec(stmt).all()

    def list_all(self) -> list[ProductPresentation]:
        statement = select(ProductPresentation)
        return list(self.db.exec(statement).all())

    def list_active(self) -> list[ProductPresentation]:
        statement = select(ProductPresentation).where(ProductPresentation.is_active == True)
        return list(self.db.exec(statement).all())

    def get_by_product_id(self, product_id: int) -> list[ProductPresentation]:
        statement = select(ProductPresentation).where(
            ProductPresentation.product_id == product_id,
        )
        return list(self.db.exec(statement).all())
    
    def get_active_by_product_id(self, product_id: int) -> list[ProductPresentation]:
        statement = select(ProductPresentation).where(
            ProductPresentation.product_id == product_id,
            ProductPresentation.is_active == True
        )
        return list(self.db.exec(statement).all())

    def get_by_name_and_product(self, name: str, product_id: int) -> Optional[ProductPresentation]:
        statement = select(ProductPresentation).where(
            ProductPresentation.name == name,
            ProductPresentation.product_id == product_id
        )
        return self.db.exec(statement).first()

    def get_by_barcode(self, barcode: str) -> Optional[ProductPresentation]:
        statement = select(ProductPresentation).where(
            ProductPresentation.barcode == barcode,
            ProductPresentation.is_active == True
        )
        return self.db.exec(statement).first()

    def clear_default_for_sale(self, product_id: int, exclude_id: Optional[int] = None) -> None:
        statement = select(ProductPresentation).where(
            ProductPresentation.product_id == product_id,
            ProductPresentation.is_default_for_sale == True
        )
        presentations = list(self.db.exec(statement).all())

        for presentation in presentations:
            if exclude_id is not None and presentation.id == exclude_id:
                continue
            presentation.is_default_for_sale = False
            self.db.add(presentation)

        self.db.commit()

    def clear_default_for_purchase(self, product_id: int, exclude_id: Optional[int] = None) -> None:
        statement = select(ProductPresentation).where(
            ProductPresentation.product_id == product_id,
            ProductPresentation.is_default_for_purchase == True
        )
        presentations = list(self.db.exec(statement).all())

        for presentation in presentations:
            if exclude_id is not None and presentation.id == exclude_id:
                continue
            presentation.is_default_for_purchase = False
            self.db.add(presentation)

        self.db.commit()

    def update(
        self,
        presentation_id: int,
        presentation_update: ProductPresentationUpdate
    ) -> Optional[ProductPresentation]:
        presentation = self.get(presentation_id)
        if not presentation:
            return None

        update_data = presentation_update.model_dump(exclude_unset=True)

        for key, value in update_data.items():
            setattr(presentation, key, value)

        self.db.add(presentation)
        self.db.commit()
        self.db.refresh(presentation)
        return presentation

    def delete(self, presentation_id: int) -> bool:
        presentation = self.get(presentation_id)
        if not presentation:
            return False

        self.db.delete(presentation)
        self.db.commit()
        return True

    def toggle_status(self, presentation: ProductPresentation) -> bool:
        presentation.is_active = not presentation.is_active
        self.db.add(presentation)
        self.db.commit()
        self.db.refresh(presentation)
        return presentation.is_active
    
    def list_purchase_options(
        self,
        only_purchased_products: bool = True,
        search: str | None = None,
        page: int = 1,
        page_size: int = 10
    ) -> tuple[list[tuple[ProductPresentation, Product]], int]:
        base_statement = (
            select(ProductPresentation, Product)
            .join(Product, ProductPresentation.product_id == Product.id) # type: ignore
            .where(
                ProductPresentation.use_for_purchase == True,
                ProductPresentation.is_active == True,
                Product.is_active == True,
            )
        )

        if only_purchased_products:
            base_statement = base_statement.where(
                Product.product_type == ProductType.COMPRADO
            )

        if search:
            search_clean = search.strip()
            search_term = f"%{search_clean}%"
            base_statement = base_statement.where(
                or_(
                    Product.name.ilike(search_term),                    # type: ignore
                    ProductPresentation.name.ilike(search_term),        # type: ignore
                    ProductPresentation.barcode.ilike(search_term)      # type: ignore
                )
            )

        count_statement = (
            select(func.count())
            .select_from(ProductPresentation)
            .join(Product, ProductPresentation.product_id == Product.id)        # type: ignore
            .where(
                ProductPresentation.use_for_purchase == True,
                ProductPresentation.is_active == True,
                Product.is_active == True,
            )
        )

        if only_purchased_products:
            count_statement = count_statement.where(
                Product.product_type == ProductType.COMPRADO
            )

        if search:
            search_clean = search.strip()
            search_term = f"%{search_clean}%"
            count_statement = count_statement.where(
                or_(
                    Product.name.ilike(search_term),                    # type: ignore
                    ProductPresentation.name.ilike(search_term),        # type: ignore
                    ProductPresentation.barcode.ilike(search_term),     # type: ignore
                )
            )

        total = self.db.exec(count_statement).one()

        statement = (
            base_statement
            .order_by(Product.name, ProductPresentation.name)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        rows = list(self.db.exec(statement).all())

        return rows, total
    
    def list_sale_options(
        self,
        sucursal_id: int,
        inventory_bucket_id: int,
        only_sellable_products: bool = True,
        search: str | None = None,
        page: int = 1,
        page_size: int = 10
    ) -> tuple[list[tuple[ProductPresentation, Product, Optional[ProductStock]]], int]:
        base_statement = (
            select(ProductPresentation, Product, ProductStock)
            .join(Product, ProductPresentation.product_id == Product.id)
            .join(
                ProductStock,
                (ProductStock.product_id == Product.id) &
                (ProductStock.sucursal_id == sucursal_id)&
                (ProductStock.inventory_bucket_id == inventory_bucket_id),
                isouter=True
            )
            .where(
                ProductPresentation.use_for_sale == True,
                ProductPresentation.is_active == True,
                Product.is_active == True,
                Product.is_sellable == True,
                ProductPresentation.sale_price.is_not(None),
            )
        )
    
        if only_sellable_products:
            base_statement = base_statement.where(
                Product.is_sellable == True
            )
    
        if search:
            search_term = f"%{search.strip()}%"
            base_statement = base_statement.where(
                or_(
                    Product.name.ilike(search_term),
                    ProductPresentation.name.ilike(search_term),
                    ProductPresentation.barcode.ilike(search_term),
                )
            )
    
        count_statement = (
            select(func.count())
            .select_from(ProductPresentation)
            .join(Product, ProductPresentation.product_id == Product.id)
            .where(
                ProductPresentation.use_for_sale == True,
                ProductPresentation.is_active == True,
                Product.is_active == True,
                Product.is_sellable == True,
                ProductPresentation.sale_price.is_not(None),
            )
        )
    
        if only_sellable_products:
            count_statement = count_statement.where(
                Product.is_sellable == True
            )
    
        if search:
            search_term = f"%{search.strip()}%"
            count_statement = count_statement.where(
                or_(
                    Product.name.ilike(search_term),
                    ProductPresentation.name.ilike(search_term),
                    ProductPresentation.barcode.ilike(search_term),
                )
            )
    
        total = self.db.exec(count_statement).one()
    
        statement = (
            base_statement
            .order_by(Product.name, ProductPresentation.name)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    
        rows = list(self.db.exec(statement).all())
    
        return rows, total