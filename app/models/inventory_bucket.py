from typing import Optional, TYPE_CHECKING
from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime, timezone

from app.utils.inventory import InventoryBucketCode

if TYPE_CHECKING:
    from app.models.sucursal import Sucursal
    from app.models.inventory_initial_load_item import InventoryInitialLoadItem
    from app.models.stock_movement import StockMovement
    from app.models.product_stock import ProductStock
    from app.models.purchase_item import PurchaseItem
    from app.models.production_consumption import ProductionConsumption
    from app.models.production_output import ProductionOutput

class InventoryBucket(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    code: InventoryBucketCode = Field(nullable=False)
    name: str = Field(nullable=False, max_length=100)
    description: Optional[str] = Field(default=None, max_length=255)
    is_active: bool = Field(default=True, nullable=False)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relaciones
    sucursal_id: int = Field(
        foreign_key="sucursal.id", 
        nullable=False, 
        index=True
    )
    sucursal: Optional["Sucursal"] = Relationship(back_populates="inventory_buckets")
    
    initial_load_items: list["InventoryInitialLoadItem"] = Relationship(
        back_populates="inventory_bucket"
    )
    
    stock_movements_as_source: list["StockMovement"] = Relationship(
        back_populates="source_bucket",
        sa_relationship_kwargs={"foreign_keys": "[StockMovement.source_bucket_id]"}
    )

    stock_movements_as_target: list["StockMovement"] = Relationship(
        back_populates="target_bucket",
        sa_relationship_kwargs={"foreign_keys": "[StockMovement.target_bucket_id]"}
    )
    
    product_stocks: list["ProductStock"] = Relationship(
        back_populates="inventory_bucket"
    )
    
    purchase_items: list["PurchaseItem"] = Relationship(
        back_populates="inventory_bucket"
    )
    
    production_consumptions: list["ProductionConsumption"] = Relationship(
        back_populates="inventory_bucket"
    )
    production_outputs: list["ProductionOutput"] = Relationship(
        back_populates="inventory_bucket"
    )
    