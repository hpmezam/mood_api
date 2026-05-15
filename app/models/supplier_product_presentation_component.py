from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, TYPE_CHECKING
from decimal import Decimal
from sqlalchemy import Column, Numeric

if TYPE_CHECKING:
    from app.models.supplier_product_presentation import SupplierProductPresentation
    from app.models.product_presentation import ProductPresentation


class SupplierProductPresentationComponent(SQLModel, table=True):

    id: Optional[int] = Field(default=None, primary_key=True)

    supplier_product_presentation_id: int = Field(
        foreign_key="supplierproductpresentation.id",
        nullable=False,
        index=True
    )

    product_presentation_id: int = Field(
        foreign_key="productpresentation.id",
        nullable=False,
        index=True
    )

    # Cantidad de unidades de esa presentación dentro del mix
    component_quantity: Decimal = Field(
        default=Decimal("1.000"),
        sa_column=Column(Numeric(12, 3), nullable=False, default=1)
    )

    # Relaciones
    supplier_product_presentation: Optional["SupplierProductPresentation"] = Relationship(
        back_populates="components"
    )

    product_presentation: Optional["ProductPresentation"] = Relationship(
        back_populates="mixed_components"
    )