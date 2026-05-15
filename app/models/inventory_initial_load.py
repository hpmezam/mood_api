from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List, TYPE_CHECKING
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime
from app.utils.inventory import InventoryInitialLoadStatus

if TYPE_CHECKING:
    from app.models.sucursal import Sucursal
    from app.models.user_sucursal import UserSucursal
    from app.models.inventory_initial_load_item import InventoryInitialLoadItem


class InventoryInitialLoad(SQLModel, table=True):

    id: Optional[int] = Field(default=None, primary_key=True)

    sucursal_id: int = Field(
        foreign_key="sucursal.id",
        nullable=False,
        index=True
    )

    user_sucursal_id: int = Field(
        foreign_key="usersucursal.id",
        nullable=False,
        index=True
    )

    status: InventoryInitialLoadStatus = Field(
        default=InventoryInitialLoadStatus.DRAFT,
        nullable=False,
        index=True
    )

    load_date: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    notes: Optional[str] = Field(default=None, max_length=255)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    # Relaciones
    sucursal: Optional["Sucursal"] = Relationship(
        back_populates="inventory_initial_loads"
    )

    user_sucursal: Optional["UserSucursal"] = Relationship(
        back_populates="inventory_initial_loads"
    )

    items: List["InventoryInitialLoadItem"] = Relationship(
        back_populates="initial_load"
    )