from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, TYPE_CHECKING
from decimal import Decimal
from sqlalchemy import Column, Numeric

if TYPE_CHECKING:
    from app.models.production import Production
    from app.models.product import Product
    from app.models.inventory_bucket import InventoryBucket


class ProductionConsumption(SQLModel, table=True):

    id: Optional[int] = Field(default=None, primary_key=True)

    production_id: int = Field(
        foreign_key="production.id",
        nullable=False,
        index=True
    )

    product_id: int = Field(
        foreign_key="product.id",
        nullable=False,
        index=True
    )
    
    inventory_bucket_id: int = Field(
        foreign_key="inventorybucket.id",
        nullable=False,
        index=True
    )

    quantity_base: Decimal = Field(
        sa_column=Column(Numeric(14, 3), nullable=False)
    )

    # Relaciones
    production: Optional["Production"] = Relationship(
        back_populates="consumptions"
    )

    product: Optional["Product"] = Relationship(
        back_populates="production_consumptions"
    )
    
    inventory_bucket: Optional["InventoryBucket"] = Relationship(
        back_populates="production_consumptions"
    )