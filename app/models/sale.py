import enum
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, TYPE_CHECKING, List

from sqlmodel import SQLModel, Field, Relationship
from app.utils.payment import PaymentMethod
from sqlalchemy import Column, Numeric, DateTime, Enum as SAEnum

if TYPE_CHECKING:
    from app.models.user_sucursal import UserSucursal
    from app.models.sale_item import SaleItem
    from app.models.cash_register import CashRegister

class Sale(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    user_sucursal_id: int = Field(foreign_key="usersucursal.id", index=True, nullable=False)

    cash_register_id: Optional[int] = Field(
        default=None,
        foreign_key="cashregister.id",
        index=True
    )

    sale_date: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    total_amount: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(12, 2), nullable=False, default=0)
    )

    payment_method: PaymentMethod = Field(
        sa_column=Column(SAEnum(PaymentMethod, name="payment_method_enum"), nullable=False)
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    # Relaciones
    user_sucursal: Optional["UserSucursal"] = Relationship(back_populates="sales")
    sale_items: List["SaleItem"] = Relationship(back_populates="sale")
    cash_register: Optional["CashRegister"] = Relationship(
        back_populates="sales"
    )