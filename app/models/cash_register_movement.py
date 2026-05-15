# app/models/cash_register_movement.py

import enum
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, TYPE_CHECKING

from sqlalchemy import Column, DateTime, Enum as SAEnum, Numeric
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.cash_register import CashRegister
    from app.models.user_sucursal import UserSucursal


class CashRegisterMovementType(str, enum.Enum):
    INCOME = "INCOME"
    EXPENSE = "EXPENSE"
    WITHDRAWAL = "WITHDRAWAL"
    FUND_TRANSFER_OUT = "FUND_TRANSFER_OUT"
    FUND_TRANSFER_IN = "FUND_TRANSFER_IN"
    ADJUSTMENT = "ADJUSTMENT"


class CashRegisterMovement(SQLModel, table=True):

    id: Optional[int] = Field(default=None, primary_key=True)

    cash_register_id: int = Field(
        foreign_key="cashregister.id",
        nullable=False,
        index=True
    )

    movement_type: CashRegisterMovementType = Field(
        sa_column=Column(
            SAEnum(
                CashRegisterMovementType,
                name="cash_register_movement_type_enum"
            ),
            nullable=False
        )
    )

    origin_type: Optional[str] = Field(
        default=None,
        max_length=50
    )

    amount: Decimal = Field(
        sa_column=Column(Numeric(12, 2), nullable=False)
    )

    balance_after: Optional[Decimal] = Field(
        default=None,
        sa_column=Column(Numeric(12, 2), nullable=True)
    )

    description: Optional[str] = Field(default=None)

    reference_type: Optional[str] = Field(
        default=None,
        max_length=30
    )

    reference_id: Optional[int] = Field(default=None)

    reference_number: Optional[str] = Field(
        default=None,
        max_length=100
    )

    created_by: Optional[int] = Field(
        default=None,
        foreign_key="usersucursal.id"
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    # RELATIONSHIPS

    cash_register: Optional["CashRegister"] = Relationship(
        back_populates="movements"
    )

    creator: Optional["UserSucursal"] = Relationship(
        sa_relationship_kwargs={
            "foreign_keys": "[CashRegisterMovement.created_by]"
        }
    )