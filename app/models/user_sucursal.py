from sqlmodel import SQLModel, Field, Relationship, UniqueConstraint
from typing import Optional, List, TYPE_CHECKING
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.sucursal import Sucursal
    from app.models.user_sucursal_role import UserSucursalRole
    from app.models.user_sucursal_permission import UserSucursalPermission
    from app.models.stock_movement import StockMovement
    from app.models.sale import Sale
    from app.models.production import Production
    from app.models.purchase import Purchase
    from app.models.cash_register import CashRegister
    from app.models.inventory_initial_load import InventoryInitialLoad

class UserSucursal(SQLModel, table=True):

    __table_args__ = (
        UniqueConstraint("user_id", "sucursal_id", name="uq_user_sucursal"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)

    user_id: int = Field(
        foreign_key="user.id",
        nullable=False,
        index=True
    )

    sucursal_id: int = Field(
        foreign_key="sucursal.id",
        nullable=False,
        index=True
    )

    assigned_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    unassigned_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True)
    )

    is_active: bool = Field(default=True, nullable=False)

    # Relaciones
    user: Optional["User"] = Relationship(
        back_populates="user_sucursales"
    )

    sucursal: Optional["Sucursal"] = Relationship(
        back_populates="user_sucursales"
    )

    roles: List["UserSucursalRole"] = Relationship(
        back_populates="user_sucursal"
    )

    permissions: List["UserSucursalPermission"] = Relationship(
        back_populates="user_sucursal"
    )

    stock_movements: List["StockMovement"] = Relationship(
        back_populates="user_sucursal"
    )

    sales: List["Sale"] = Relationship(
        back_populates="user_sucursal"
    )

    productions: List["Production"] = Relationship(
        back_populates="user_sucursal"
    )

    purchases_created: List["Purchase"] = Relationship(
        back_populates="created_by_user_sucursal"
    )

    cash_registers: List["CashRegister"] = Relationship(
        back_populates="user_sucursal",
        sa_relationship_kwargs={
            "foreign_keys": "[CashRegister.user_sucursal_id]"
        }
    )

    inventory_initial_loads: List["InventoryInitialLoad"] = Relationship(
        back_populates="user_sucursal"
    )