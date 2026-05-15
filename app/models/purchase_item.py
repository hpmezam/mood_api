from sqlmodel import Field, Relationship, SQLModel
from typing import Optional, TYPE_CHECKING
from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy import Column, Numeric, DateTime, String

if TYPE_CHECKING:
    from app.models.purchase import Purchase
    from app.models.product_presentation import ProductPresentation
    from app.models.supplier_product_presentation import SupplierProductPresentation
    from app.models.inventory_bucket import InventoryBucket

class PurchaseItem(SQLModel, table=True):

    id: Optional[int] = Field(default=None, primary_key=True)

    purchase_id: int = Field(
        foreign_key="purchase.id",
        nullable=False,
        index=True
    )
    
    supplier_product_presentation_id: Optional[int] = Field(
        default=None,
        foreign_key="supplierproductpresentation.id",
        nullable=True,
        index=True
    )

    product_presentation_id: Optional[int] = Field(
        default=None,
        foreign_key="productpresentation.id",
        nullable=True,
        index=True
    )
    
    inventory_bucket_id: int = Field(
        foreign_key="inventorybucket.id",
        nullable=False,
        index=True
    )

    # ------------------------
    # CANTIDADES
    # ------------------------
    packages_qty: Decimal = Field(
        default=Decimal("0"),
        sa_column=Column(Numeric(12, 3), nullable=False, default=0),
        description="Cantidad de presentaciones completas (cajas, cubetas, quintales, etc.)"
    )
    
    units_qty: Decimal = Field(
        default=Decimal("0"),
        sa_column=Column(Numeric(12, 3), nullable=False, default=0),
        description="Cantidad adicional en unidad base (botellas, huevos, kg, etc.)"
    )

    quantity: Decimal = Field(
        sa_column=Column(Numeric(12, 3), nullable=False),
        description="Cantidad equivalente en la presentación comprada"
    )

    conversion_factor: Decimal = Field(
        sa_column=Column(Numeric(12, 3), nullable=False),
        description="Factor de conversión hacia unidad base"
    )

    total_base_units: Decimal = Field(
        sa_column=Column(Numeric(12, 3), nullable=False),
        description="Total en unidad base (stock real)"
    )

    # ------------------------
    # INFO PROVEEDOR
    # ------------------------   
    supplier_product_code: Optional[str] = Field(
        default=None,
        sa_column=Column(String(50), nullable=True)
    )

    supplier_product_name: Optional[str] = Field(
        default=None,
        sa_column=Column(String(255), nullable=True)
    )

    # ------------------------
    # COSTOS
    # ------------------------
    unit_cost_without_tax: Decimal = Field(
        sa_column=Column(Numeric(12, 6), nullable=False),
        description="Costo de la presentación sin IVA"
    )
    
    # ------------------------
    # DESCUENTOS (opcionales)
    # ------------------------
    discount_rate: Decimal = Field(
        default=Decimal("0"),
        sa_column=Column(Numeric(5, 4), nullable=False, default=0),
    )

    discount_amount: Decimal = Field(
        default=Decimal("0"),
        sa_column=Column(Numeric(12, 2), nullable=False, default=0),
    )

    # ------------------------
    # IMPUESTOS
    # ------------------------
    tax_rate: Decimal = Field(
        default=Decimal("0"),
        sa_column=Column(Numeric(5, 4), nullable=False, default=0)
    )

    unit_tax_amount: Decimal = Field(
        default=Decimal("0"),
        sa_column=Column(Numeric(12, 6), nullable=False, default=0)
    )

    unit_cost_with_tax: Decimal = Field(
        sa_column=Column(Numeric(12, 6), nullable=False),

    )

    # ------------------------
    # TOTALES
    # ------------------------
    subtotal_without_tax: Decimal = Field(
        sa_column=Column(Numeric(12, 2), nullable=False)
    )
    
    subtotal_after_discount: Decimal = Field(
        sa_column=Column(Numeric(12, 2), nullable=False),
        description="Subtotal luego de aplicar descuento y antes de impuestos"
    )

    tax_amount: Decimal = Field(
        default=Decimal("0"),
        sa_column=Column(Numeric(12, 2), nullable=False, default=0)
    )

    line_total: Optional[Decimal] = Field(
        sa_column=Column(Numeric(12, 2), nullable=False)
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    # ------------------------
    # RELACIONES
    # ------------------------
    purchase: Optional["Purchase"] = Relationship(
        back_populates="purchase_items"
    )

    product_presentation: Optional["ProductPresentation"] = Relationship(
        back_populates="purchase_items"
    )
    
    supplier_product_presentation: Optional["SupplierProductPresentation"] = Relationship(
        back_populates="purchase_items"
    )
    
    inventory_bucket: Optional["InventoryBucket"] = Relationship(
        back_populates="purchase_items"
    )