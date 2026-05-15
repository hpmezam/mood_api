from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime, timezone
from typing import List, Optional, TYPE_CHECKING
from enum import Enum
from app.utils.product import ProductType, BaseUnit

if TYPE_CHECKING:
    from app.models.product_presentation import ProductPresentation
    from app.models.product_stock import ProductStock
    from app.models.production_consumption import ProductionConsumption
    from app.models.production_output import ProductionOutput
    from app.models.stock_movement import StockMovement
    from app.models.inventory_initial_load_item import InventoryInitialLoadItem
    
class Product(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    
    name: str=Field(index=True, max_length= 100)
    description: Optional[str] = None
    
    product_type: ProductType = Field(nullable=False)
    base_unit: BaseUnit = Field(nullable=False)
    
    is_sellable: bool = Field(default=False, nullable=False)
    is_usable_in_production: bool = Field(default=False, nullable=False)
    is_active: bool = Field(default=True, nullable=False)
    
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relaciones
    presentations: List["ProductPresentation"] = Relationship(
        back_populates="product"
    )

    stocks: List["ProductStock"] = Relationship(
        back_populates="product"
    )

    stock_movements: List["StockMovement"] = Relationship(
        back_populates="product"
    )

    initial_load_items: List["InventoryInitialLoadItem"] = Relationship(
        back_populates="product"
    )

    production_consumptions: List["ProductionConsumption"] = Relationship(
        back_populates="product"
    )

    production_outputs: List["ProductionOutput"] = Relationship(
        back_populates="product"
    )