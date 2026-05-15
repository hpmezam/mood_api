from typing import Optional, TYPE_CHECKING
from decimal import Decimal
from datetime import datetime, timezone

from sqlmodel import SQLModel, Field, Relationship
from sqlalchemy import Column, Numeric, DateTime, UniqueConstraint

if TYPE_CHECKING:
    from app.models.sucursal import Sucursal
    from app.models.product import Product
    from app.models.inventory_bucket import InventoryBucket


class ProductStock(SQLModel, table=True):
    __table_args__ = (
        UniqueConstraint(
            "sucursal_id", 
            "product_id", 
            "inventory_bucket_id",
            name="uq_productstock_sucursal_product"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)

    sucursal_id: int = Field(
        foreign_key="sucursal.id",
        nullable=False,
        index=True,
    )

    product_id: int = Field(
        foreign_key="product.id",
        nullable=False,
        index=True,
    )
    
    inventory_bucket_id: int = Field(
        foreign_key="inventorybucket.id",
        nullable=False,
        index=True
    )

    quantity_base: Decimal = Field(
        default=Decimal("0.000"),
        sa_column=Column(Numeric(14, 3), nullable=False, default=0),
    )

    avg_cost: Optional[Decimal] = Field(
        default=None,
        sa_column=Column(Numeric(14, 6), nullable=True),
    )

    min_stock: Optional[Decimal] = Field(
        default=None,
        sa_column=Column(Numeric(14, 3), nullable=True),
    )

    reorder_point: Optional[Decimal] = Field(
        default=None,
        sa_column=Column(Numeric(14, 3), nullable=True),
    )

    reorder_quantity: Optional[Decimal] = Field(
        default=None,
        sa_column=Column(Numeric(14, 3), nullable=True),
    )

    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )

    # Relaciones
    sucursal: Optional["Sucursal"] = Relationship(back_populates="product_stocks")
    product: Optional["Product"] = Relationship(back_populates="stocks")
    
    inventory_bucket: Optional["InventoryBucket"] = Relationship(
        back_populates="product_stocks"
    )