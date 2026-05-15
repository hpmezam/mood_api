import enum
from datetime import datetime, timezone
from typing import Optional, TYPE_CHECKING, List
from decimal import Decimal

from sqlmodel import Field, Relationship, SQLModel
from sqlalchemy import Column, Numeric, DateTime, Enum as SAEnum
from app.schemas.purchase import PurchaseStatus
from app.utils.payment import PaymentMethod

if TYPE_CHECKING:
    from app.models.supplier import Supplier
    from app.models.sucursal import Sucursal
    from app.models.user_sucursal import UserSucursal
    from app.models.purchase_item import PurchaseItem
    from app.models.cash_register import CashRegister

class Purchase(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    supplier_id: int = Field(foreign_key="supplier.id", nullable=False)
    sucursal_id: int = Field(foreign_key="sucursal.id", nullable=False)

    cash_register_id: Optional[int] = Field(
        default=None,
        foreign_key="cashregister.id",
        index=True
    )

    purchase_date: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    invoice_number: Optional[str] = None
    authorization_code: Optional[str] = None

    subtotal_0: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(12, 2), nullable=False, default=0)
    )

    subtotal_taxable: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(12, 2), nullable=False, default=0)
    )

    subtotal: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(12, 2), nullable=False, default=0)
    )

    tax_total: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(12, 2), nullable=False, default=0)
    )

    total_amount: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(12, 2), nullable=False, default=0)
    )

    status: PurchaseStatus = Field(default=PurchaseStatus.DRAFT, nullable=False)

    created_by: int = Field(foreign_key="usersucursal.id", nullable=False)
    
    payment_method: PaymentMethod = Field(
        sa_column=Column(
            SAEnum(PaymentMethod, name="purchase_payment_method_enum"),
            nullable=False
        )
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    # Relaciones
    supplier: Optional["Supplier"] = Relationship(back_populates="purchases")
    sucursal: Optional["Sucursal"] = Relationship(back_populates="purchases")
    
    created_by_user_sucursal: Optional["UserSucursal"] = Relationship(
        back_populates="purchases_created"
    )
    purchase_items: List["PurchaseItem"] = Relationship(back_populates="purchase")
    cash_register: Optional["CashRegister"] = Relationship(
        back_populates="purchases"
    )