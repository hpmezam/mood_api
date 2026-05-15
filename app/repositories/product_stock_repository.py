from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import func, case
from sqlmodel import Session, select

from app.models.product_stock import ProductStock
from app.models.product import Product
from app.models.inventory_bucket import InventoryBucket
from sqlalchemy import text

class ProductStockRepository:
    """
    Repositorio para consultar y actualizar saldos actuales de productos por sucursal.
    """

    def __init__(self, db: Session):
        self.db = db

    def get(self, stock_id: int) -> Optional[ProductStock]:
        return self.db.get(ProductStock, stock_id)

    def get_by_sucursal_and_product(
        self,
        sucursal_id: int,
        product_id: int,
    ) -> list[ProductStock]:
        statement = select(ProductStock).where(
            ProductStock.sucursal_id == sucursal_id,
            ProductStock.product_id == product_id,
        )
        return list(self.db.exec(statement).all())
    
    def get_by_sucursal_product_and_bucket(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
    ) -> Optional[ProductStock]:
        statement = select(ProductStock).where(
            ProductStock.sucursal_id == sucursal_id,
            ProductStock.product_id == product_id,
            ProductStock.inventory_bucket_id == inventory_bucket_id,
        )
        return self.db.exec(statement).first()

    def create(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
        quantity_base: Decimal,
        avg_cost: Optional[Decimal] = None,
        min_stock: Optional[Decimal] = None,
        reorder_point: Optional[Decimal] = None,
        reorder_quantity: Optional[Decimal] = None,
    ) -> ProductStock:
        obj = ProductStock(
            sucursal_id=sucursal_id,
            product_id=product_id,
            inventory_bucket_id=inventory_bucket_id,
            quantity_base=quantity_base,
            avg_cost=avg_cost,
            min_stock=min_stock,
            reorder_point=reorder_point,
            reorder_quantity=reorder_quantity,
            updated_at=datetime.now(timezone.utc),
        )
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def save(self, obj: ProductStock) -> ProductStock:
        obj.updated_at = datetime.now(timezone.utc)
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def list_by_sucursal(self, sucursal_id: int) -> list[ProductStock]:
        statement = (
            select(ProductStock)
            .where(ProductStock.sucursal_id == sucursal_id)
            .order_by(ProductStock.updated_at.desc())                   # type: ignore
        )
        return list(self.db.exec(statement).all())

    def list_table_by_sucursal(
        self,
        sucursal_id: int,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ):
        statement = (
            select(
                ProductStock.id.label("id"),                                        # type: ignore
                ProductStock.sucursal_id.label("sucursal_id"),                      # type: ignore
                ProductStock.product_id.label("product_id"),                        # type: ignore
                Product.name.label("product_name"),                                 # type: ignore
                Product.base_unit.label("base_unit"),                               # type: ignore
                ProductStock.inventory_bucket_id.label("inventory_bucket_id"),      # type: ignore
                InventoryBucket.name.label("inventory_bucket_name"),                # type: ignore
                InventoryBucket.code.label("inventory_bucket_code"),                # type: ignore               
                ProductStock.quantity_base.label("quantity_base"),                  # type: ignore
                ProductStock.avg_cost.label("avg_cost"),                            # type: ignore
                ProductStock.min_stock.label("min_stock"),                          # type: ignore
                ProductStock.reorder_point.label("reorder_point"),                  # type: ignore
                ProductStock.reorder_quantity.label("reorder_quantity"),            # type: ignore
                ProductStock.updated_at.label("updated_at"),                        # type: ignore
            )
            .select_from(ProductStock)
            .join(Product, Product.id == ProductStock.product_id)
            .join(InventoryBucket, InventoryBucket.id == ProductStock.inventory_bucket_id)
            .where(ProductStock.sucursal_id == sucursal_id)
        )

        count_statement = (
            select(func.count())
            .select_from(ProductStock)
            .join(Product, Product.id == ProductStock.product_id)                           # type: ignore
            .join(InventoryBucket, InventoryBucket.id == ProductStock.inventory_bucket_id)  # type: ignore
            .where(ProductStock.sucursal_id == sucursal_id)
        )

        if search:
            pattern = f"%{search.strip()}%"
            statement = statement.where(
                Product.name.ilike(pattern) | InventoryBucket.name.ilike(pattern)  # type: ignore
            )
            count_statement = count_statement.where(
                Product.name.ilike(pattern) | InventoryBucket.name.ilike(pattern)  # type: ignore
            )

        statement = statement.order_by(
            Product.name.asc(),             # type: ignore
            InventoryBucket.name.asc(),     # type: ignore
        ).offset(skip).limit(limit)  

        rows = self.db.exec(statement).all()
        total = self.db.exec(count_statement).one()

        return rows, total

    def get_product_status_summary(self, sucursal_id: int):
        subquery = (
            select(
                Product.id,
                Product.is_active
            )
            .join(ProductStock, Product.id == ProductStock.product_id) # type: ignore
            .where(ProductStock.sucursal_id == sucursal_id)
            .distinct()
            .subquery()
        )

        statement = select(
            func.sum(case((subquery.c.is_active == True, 1), else_=0)).label("activos"),
            func.sum(case((subquery.c.is_active == False, 1), else_=0)).label("inactivos"),
        )

        result = self.db.exec(statement).one()

        return {
            "activos": result.activos or 0,     # type: ignore
            "inactivos": result.inactivos or 0, # type: ignore
        }