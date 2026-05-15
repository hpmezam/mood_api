from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, TYPE_CHECKING, List
from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy import Column, Numeric, DateTime, Boolean

if TYPE_CHECKING:
    from app.models.supplier import Supplier
    from app.models.product_presentation import ProductPresentation
    from app.models.purchase_item import PurchaseItem
    from app.models.supplier_product_presentation_component import SupplierProductPresentationComponent

class SupplierProductPresentation(SQLModel, table=True):

    id: Optional[int] = Field(default=None, primary_key=True)

    supplier_id: int = Field(
        foreign_key="supplier.id",
        nullable=False,
        index=True
    )

    product_presentation_id: Optional[int] = Field(
        default=None,
        foreign_key="productpresentation.id",
        nullable=True,
        index=True
    )

    supplier_product_code: Optional[str] = Field(
        default=None,
        max_length=100
    )

    supplier_product_name: Optional[str] = Field(
        default=None,
        max_length=150
    )

    last_cost_without_tax: Optional[Decimal] = Field(
        default=None,
        sa_column=Column(Numeric(12, 6), nullable=True)
    )

    tax_rate: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(5, 2), nullable=False, default=0)
    )
    
    is_mixed: bool = Field(
        default=False,
        sa_column=Column(Boolean, nullable=False, default=False)
    )

    is_active: bool = Field(default=True, nullable=False)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    # Relaciones
    supplier: Optional["Supplier"] = Relationship(
        back_populates="supplier_presentations"
    )

    product_presentation: Optional["ProductPresentation"] = Relationship(
        back_populates="supplier_presentations"
    )
    
    purchase_items: List["PurchaseItem"] = Relationship(
        back_populates="supplier_product_presentation"
    )
    
    components: List["SupplierProductPresentationComponent"] = Relationship(
        back_populates="supplier_product_presentation"
    )