from sqlmodel import SQLModel, Field, Relationship, UniqueConstraint
from typing import Optional, TYPE_CHECKING
from decimal import Decimal
from sqlalchemy import Column, Numeric

if TYPE_CHECKING:
    from app.models.inventory_initial_load import InventoryInitialLoad
    from app.models.product import Product
    from app.models.product_presentation import ProductPresentation
    from app.models.inventory_bucket import InventoryBucket


class InventoryInitialLoadItem(SQLModel, table=True):

    __table_args__ = (
        UniqueConstraint("initial_load_id", "product_presentation_id", "inventory_bucket_id"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)

    initial_load_id: int = Field(
        foreign_key="inventoryinitialload.id",
        nullable=False,
        index=True
    )

    product_id: int = Field(
        foreign_key="product.id",
        nullable=False,
        index=True
    )

    product_presentation_id: int = Field(
        foreign_key="productpresentation.id",
        nullable=False,
        index=True
    )
    
    inventory_bucket_id: int = Field(
        foreign_key="inventorybucket.id",
        nullable=False,
        index=True
    )

    # Cantidad de presentaciones (ej: 5 sacos)
    quantity: Decimal = Field(
        sa_column=Column(Numeric(14, 3), nullable=False)
    )

    # Factor de conversión congelado históricamente
    conversion_factor: Decimal = Field(
        sa_column=Column(Numeric(14, 6), nullable=False)
    )

    # Cantidad en unidad base (ej: 250 kg)
    quantity_base: Decimal = Field(
        sa_column=Column(Numeric(14, 3), nullable=False)
    )

    # Costo por presentación
    unit_cost_without_tax: Decimal = Field(
        sa_column=Column(Numeric(14, 4), nullable=False)
    )

    # Costo total del item
    total_cost: Decimal = Field(
        sa_column=Column(Numeric(14, 4), nullable=False)
    )

    # Relaciones
    initial_load: Optional["InventoryInitialLoad"] = Relationship(
        back_populates="items"
    )

    product: Optional["Product"] = Relationship(
        back_populates="initial_load_items"
    )

    product_presentation: Optional["ProductPresentation"] = Relationship(
    back_populates="initial_load_items"
    )
    
    inventory_bucket: Optional["InventoryBucket"] = Relationship(
        back_populates="initial_load_items"
    )