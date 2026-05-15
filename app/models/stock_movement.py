from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime, timezone
from typing import Optional, TYPE_CHECKING
from decimal import Decimal
from sqlalchemy import Column, Numeric

from app.utils.movement import MovementType, ReferenceType

if TYPE_CHECKING:
    from app.models.sucursal import Sucursal
    from app.models.user_sucursal import UserSucursal
    from app.models.product import Product
    from app.models.inventory_bucket import InventoryBucket


class StockMovement(SQLModel, table=True):

    id: Optional[int] = Field(default=None, primary_key=True)

    # Sucursal donde ocurre el movimiento
    sucursal_id: int = Field(
        foreign_key="sucursal.id",
        nullable=False,
        index=True
    )

    # Usuario que realizó la operación
    user_sucursal_id: Optional[int] = Field(
        default=None,
        foreign_key="usersucursal.id",
        index=True
    )

    # Producto afectado
    product_id: int = Field(
        foreign_key="product.id",
        nullable=False,
        index=True
    )
    
    # Bucket origen
    source_bucket_id: Optional[int] = Field(
        default=None,
        foreign_key="inventorybucket.id",
        index=True
    )
    
    # Bucket destino
    target_bucket_id: Optional[int] = Field(
        default=None,
        foreign_key="inventorybucket.id",
        index=True
    )

    # Cantidad en unidad base
    quantity_base: Decimal = Field(
        sa_column=Column(Numeric(12, 3), nullable=False)
    )

    # Tipo de movimiento
    movement_type: MovementType = Field(nullable=False)

    # referencia al documento origen
    reference_type: Optional[ReferenceType] = Field(default=None, nullable=True)
    reference_id: Optional[int] = Field(default=None)

    unit_cost_base: Optional[Decimal] = Field(
        default=None,
        sa_column=Column(Numeric(14, 6), nullable=True)
    )
    
    total_cost: Optional[Decimal] = Field(
        default=None,
        sa_column=Column(Numeric(14, 6), nullable=True)
    )
    
    notes: Optional[str] = Field(default=None, nullable=True)
    
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Relaciones
    sucursal: Optional["Sucursal"] = Relationship(
        back_populates="stock_movements"
    )

    user_sucursal: Optional["UserSucursal"] = Relationship(
        back_populates="stock_movements"
    )

    product: Optional["Product"] = Relationship(
        back_populates="stock_movements"
    )
    
    source_bucket: Optional["InventoryBucket"] = Relationship(
        back_populates="stock_movements_as_source",
        sa_relationship_kwargs={"foreign_keys": "[StockMovement.source_bucket_id]"}
    )

    target_bucket: Optional["InventoryBucket"] = Relationship(
        back_populates="stock_movements_as_target",
        sa_relationship_kwargs={"foreign_keys": "[StockMovement.target_bucket_id]"}
    )