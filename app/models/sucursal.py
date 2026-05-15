from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List, TYPE_CHECKING
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime

from app.models.purchase import Purchase

if TYPE_CHECKING:
    from app.models.person import Person
    from app.models.user_sucursal import UserSucursal
    from app.models.stock_movement import StockMovement
    from app.models.product_stock import ProductStock
    from app.models.inventory_initial_load import InventoryInitialLoad
    from app.models.cash_register import CashRegister
    from app.models.inventory_bucket import InventoryBucket

class Sucursal(SQLModel, table=True):
    """
    NOTA:
    Por ahora la sucursal solo maneja owner_person_id.
    Está previsto agregar manager_person_id (jefe de sucursal)
    en una siguiente iteración del proyecto.
    """
    id: Optional[int] = Field(default=None, primary_key=True)

    name: str
    address: Optional[str] = None
    phone: Optional[str] = None

    owner_person_id: Optional[int] = Field(
        default=None, 
        foreign_key="person.id", 
        nullable=True, 
        index=True
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )
    
    is_active: bool = Field(default=True, nullable=False)

    # Relaciones
    owner: Optional["Person"] = Relationship(
        back_populates="sucursales"
    )
    
    user_sucursales: List["UserSucursal"] = Relationship(
        back_populates="sucursal"
    )
    
    stock_movements: List["StockMovement"] = Relationship(
        back_populates="sucursal"
    )
    
    purchases: List["Purchase"] = Relationship(
        back_populates="sucursal"
    )
    
    product_stocks: List["ProductStock"] = Relationship(
        back_populates="sucursal"
    )
    
    inventory_initial_loads: List["InventoryInitialLoad"] = Relationship(
        back_populates="sucursal"
    )
    
    cash_registers: List["CashRegister"] = Relationship(
        back_populates="sucursal"
    )
    
    inventory_buckets: List["InventoryBucket"] = Relationship(
        back_populates="sucursal"
    )