from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, TYPE_CHECKING
from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy import Column, Numeric, DateTime

if TYPE_CHECKING:
    from app.models.sale import Sale
    from app.models.product_presentation import ProductPresentation

class SaleItem(SQLModel, table=True):

    id: Optional[int] = Field(default=None, primary_key=True)

    sale_id: int = Field(
        foreign_key="sale.id",
        nullable=False,
        index=True
    )

    product_presentation_id: int = Field(
        foreign_key="productpresentation.id",
        nullable=False,
        index=True
    )

    quantity: Decimal = Field(
        sa_column=Column(Numeric(12, 3), nullable=False)
    )

    conversion_factor: Decimal = Field(
        sa_column=Column(Numeric(12, 3), nullable=False)
    )

    total_base_units: Decimal = Field(
        sa_column=Column(Numeric(12, 3), nullable=False)
    )

    unit_price_without_tax: Decimal = Field(
        sa_column=Column(Numeric(12, 6), nullable=False)
    )

    tax_rate: Decimal = Field(
        sa_column=Column(Numeric(5, 4), nullable=False, default=0)
    )

    unit_tax_amount: Decimal = Field(
        sa_column=Column(Numeric(12, 6), nullable=False, default=0)
    )

    unit_price_with_tax: Decimal = Field(
        sa_column=Column(Numeric(12, 6), nullable=False)
    )

    subtotal_without_tax: Decimal = Field(
        sa_column=Column(Numeric(12, 2), nullable=False)
    )

    tax_amount: Decimal = Field(
        sa_column=Column(Numeric(12, 2), nullable=False, default=0)
    )

    subtotal: Decimal = Field(
        sa_column=Column(Numeric(12, 2), nullable=False)
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    # Relaciones
    sale: Optional["Sale"] = Relationship(
        back_populates="sale_items"
    )

    product_presentation: Optional["ProductPresentation"] = Relationship(
        back_populates="sale_items"
    )