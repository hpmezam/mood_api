# app/models/cash_count_detail.py

from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, TYPE_CHECKING

from sqlalchemy import Column, DateTime, Numeric
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.cash_register import CashRegister


class CashCountDetail(SQLModel, table=True):

    id: Optional[int] = Field(default=None, primary_key=True)

    cash_register_id: int = Field(
        foreign_key="cashregister.id",
        nullable=False,
        index=True
    )

    denomination: Decimal = Field(
        sa_column=Column(
            Numeric(12, 2),
            nullable=False,
            comment="100 | 50 | 20 | 10 | 5 | 1 | 0.25"
        )
    )

    quantity: int = Field(
        nullable=False,
        default=0
    )

    subtotal: Decimal = Field(
        sa_column=Column(Numeric(12, 2), nullable=False)
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    # RELATIONSHIPS

    cash_register: Optional["CashRegister"] = Relationship(
        back_populates="count_details"
    )