from typing import List, Optional
from decimal import Decimal

from sqlmodel import Session, select
from sqlalchemy import func

from app.models.inventory_initial_load_item import InventoryInitialLoadItem
from app.models.product import Product
from app.models.product_presentation import ProductPresentation
from app.models.inventory_bucket import InventoryBucket
from sqlalchemy import or_

class InventoryInitialLoadItemRepository:

    def __init__(self, db: Session):
        self.db = db

    def create(self, obj: InventoryInitialLoadItem) -> InventoryInitialLoadItem:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get(self, item_id: int) -> Optional[InventoryInitialLoadItem]:
        return self.db.get(InventoryInitialLoadItem, item_id)

    def list_by_initial_load(self, initial_load_id: int) -> List[InventoryInitialLoadItem]:
        statement = select(InventoryInitialLoadItem).where(
            InventoryInitialLoadItem.initial_load_id == initial_load_id
        )
        return list(self.db.exec(statement).all())

    def get_by_load_and_presentation(
        self,
        initial_load_id: int,
        product_presentation_id: int
    ) -> Optional[InventoryInitialLoadItem]:
        statement = select(InventoryInitialLoadItem).where(
            InventoryInitialLoadItem.initial_load_id == initial_load_id,
            InventoryInitialLoadItem.product_presentation_id == product_presentation_id
        )
        return self.db.exec(statement).first()
    
    def get_by_load_presentation_and_bucket(
        self,
        initial_load_id: int,
        product_presentation_id: int,
        inventory_bucket_id: int
    ) -> Optional[InventoryInitialLoadItem]:
        statement = select(InventoryInitialLoadItem).where(
            InventoryInitialLoadItem.initial_load_id == initial_load_id,
            InventoryInitialLoadItem.product_presentation_id == product_presentation_id,
            InventoryInitialLoadItem.inventory_bucket_id == inventory_bucket_id
        )
        return self.db.exec(statement).first()

    def save(self, obj: InventoryInitialLoadItem) -> InventoryInitialLoadItem:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, obj: InventoryInitialLoadItem) -> None:
        self.db.delete(obj)
        self.db.commit()

    # =========================================================
    # TABLA OPTIMIZADA
    # =========================================================
    def get_table_rows(
        self,
        initial_load_id: int,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ):
        item_table = InventoryInitialLoadItem.__table__                     #type: ignore
        product_table = Product.__table__                                   #type: ignore
        presentation_table = ProductPresentation.__table__                  #type: ignore
        bucket_table = InventoryBucket.__table__                            #type: ignore

        base_query = (
            select(
                item_table.c.id,
                item_table.c.product_id,
                product_table.c.name.label("product_name"),
                
                item_table.c.product_presentation_id,
                presentation_table.c.name.label("presentation_name"),
                presentation_table.c.barcode.label("barcode"),
                
                item_table.c.inventory_bucket_id,
                bucket_table.c.name.label("inventory_bucket_name"),
                bucket_table.c.code.label("inventory_bucket_code"),
                
                item_table.c.quantity,
                item_table.c.conversion_factor,
                item_table.c.quantity_base,
                item_table.c.unit_cost_without_tax,
                item_table.c.total_cost,
            )                                                               #type: ignore
            .select_from(item_table)
            .join(product_table, product_table.c.id == item_table.c.product_id)
            .join(
                presentation_table,
                presentation_table.c.id == item_table.c.product_presentation_id,
            )
            .join(
                bucket_table,
                bucket_table.c.id == item_table.c.inventory_bucket_id,
            )
            .where(item_table.c.initial_load_id == initial_load_id)
            .order_by(item_table.c.id.desc())
        )

        count_query = (
            select(func.count())
            .select_from(item_table)
            .join(product_table, product_table.c.id == item_table.c.product_id)
            .join(
                presentation_table,
                presentation_table.c.id == item_table.c.product_presentation_id,
            )
            .join(
                bucket_table,
                bucket_table.c.id == item_table.c.inventory_bucket_id,
            )
            .where(item_table.c.initial_load_id == initial_load_id)
        )

        if search:
            search = search.strip()
            pattern = f"%{search}%"
        
            search_filter = or_(
                product_table.c.name.ilike(pattern),
                presentation_table.c.name.ilike(pattern),
        
                # búsqueda exacta barcode
                presentation_table.c.barcode == search,
        
                # búsqueda parcial barcode
                presentation_table.c.barcode.ilike(pattern),
            )
        
            base_query = base_query.where(search_filter)
            count_query = count_query.where(search_filter)
        
        rows = self.db.exec(
            base_query.offset(skip).limit(limit)
        ).all()

        total_filtered = self.db.exec(count_query).one()

        total_valued_amount = self.db.exec(
            select(func.coalesce(func.sum(item_table.c.total_cost), 0))
            .where(item_table.c.initial_load_id == initial_load_id)
        ).one()

        return rows, total_filtered, Decimal(str(total_valued_amount))