from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime, timezone
from typing import Optional, TYPE_CHECKING
import enum
if TYPE_CHECKING:
    from app.models.production import Production
    from app.models.product import Product
class itemType(str, enum.Enum):
    INPUT  = "INPUT"
    OUTPUT = "OUTPUT"
class ProductionItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    production_id: int = Field(foreign_key="production.id", index=True)
    product_id: int = Field(foreign_key="product.id", index=True)
    quantity: Optional[int] = None
    item_type: Optional[itemType] = Field(default=None, index=True)  # Ejemplo: 'input' o 'output'
    # Relaciones
    # production: Optional["Production"] = Relationship(back_populates="production_items")
    # product: Optional["Product"] = Relationship(back_populates="product_items")