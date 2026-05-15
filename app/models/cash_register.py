import enum
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, TYPE_CHECKING, List

from sqlmodel import SQLModel, Field, Relationship
from sqlalchemy import Column, Numeric, DateTime, Enum as SAEnum

if TYPE_CHECKING:
    from app.models.sucursal import Sucursal
    from app.models.user_sucursal import UserSucursal
    from app.models.cash_register_movement import CashRegisterMovement
    from app.models.cash_count_detail import CashCountDetail
    from app.models.sale import Sale
    from app.models.purchase import Purchase

class CashRegisterStatus(str, enum.Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"

class OpeningCashSource(str, enum.Enum):
    MANUAL = "MANUAL"
    PREVIOUS_SESSION = "PREVIOUS_SESSION"
    INITIAL_LOAD = "INITIAL_LOAD"
    ADJUSTMENT = "ADJUSTMENT"
    
class CashRegisterMovementType(str, enum.Enum):
    INCOME = "INCOME"
    EXPENSE = "EXPENSE"
    WITHDRAWAL = "WITHDRAWAL"

class CashRegister(SQLModel, table=True):

    id: Optional[int] = Field(default=None, primary_key=True)
    
    register_code: str = Field(
        nullable=False,
        index=True,
        max_length=50
    )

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

    opened_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    closed_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True)
    )

    opening_cash: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(12, 2), nullable=False, default=0)
    )

    opening_cash_source: OpeningCashSource = Field(
        default=OpeningCashSource.MANUAL,
        sa_column=Column(
            SAEnum(
                OpeningCashSource,
                name="opening_cash_source_enum"
            ),
            nullable=False
        )
    )

    # =========================
    # ESPERADO DEL SISTEMA
    # =========================
    
    expected_cash: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(12, 2), nullable=False, default=0)
    )

    expected_transfer: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(12, 2), nullable=False, default=0)
    )

    total_expected: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(12, 2), nullable=False, default=0)
    )

    # =========================
    # CONTEO REAL
    # =========================
    
    actual_cash: Optional[Decimal] = Field(
        default=None,
        sa_column=Column(Numeric(12, 2), nullable=True)
    )

    difference: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(12, 2), nullable=False, default=0)
    )

    # =========================
    # CIERRE
    # =========================
    
    cash_left_for_next_session: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(12, 2), nullable=False, default=0)
    )

    cash_removed: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(12, 2), nullable=False, default=0)
    )

    opening_notes: Optional[str] = Field(default=None)

    closing_notes: Optional[str] = Field(default=None)

    closed_by: Optional[int] = Field(
        default=None,
        foreign_key="usersucursal.id"
    )
    
    status: CashRegisterStatus = Field(
        default=CashRegisterStatus.OPEN,
        sa_column=Column(
            SAEnum(
                CashRegisterStatus,
                name="cash_register_status_enum"
            ),
            nullable=False
        )
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    sucursal: Optional["Sucursal"] = Relationship(
        back_populates="cash_registers"
    )
    
    user_sucursal: Optional["UserSucursal"] = Relationship(
        sa_relationship_kwargs={
            "foreign_keys": "[CashRegister.user_sucursal_id]"
        },
        back_populates="cash_registers"
    )

    movements: List["CashRegisterMovement"] = Relationship(
        back_populates="cash_register"
    )

    count_details: List["CashCountDetail"] = Relationship(
        back_populates="cash_register"
    )
    
    sales: List["Sale"] = Relationship(
        back_populates="cash_register"
    )
    
    purchases: List["Purchase"] = Relationship(
        back_populates="cash_register"
    )
