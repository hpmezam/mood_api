from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime, timezone
from typing import List, Optional, TYPE_CHECKING
from app.utils.product import BarcodeType

if TYPE_CHECKING:
    from app.models.sale_item import SaleItem
    from app.models.product import Product
    from app.models.purchase_item import PurchaseItem
    from app.models.supplier_product_presentation import SupplierProductPresentation
    from app.models.inventory_initial_load_item import InventoryInitialLoadItem
    from app.models.supplier_product_presentation_component import SupplierProductPresentationComponent
    
class ProductPresentation(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    
    product_id: int = Field(foreign_key="product.id", index=True, nullable=False)
    name: str = Field(index=True, max_length=100, nullable=False)
    
    conversion_factor: float = Field(
        nullable=False,
        gt=0,
        description="Cuántas unidades base representa esta presentación"
    )
    
    use_for_purchase: bool = Field(default=False, nullable=False)
    use_for_sale: bool = Field(default=True, nullable=False)

    is_default_for_purchase: bool = Field(default=False, nullable=False)
    is_default_for_sale: bool = Field(default=False, nullable=False)
    
    barcode: Optional[str] = Field(default=None, index=True, unique=True, max_length=100)
    barcode_type: Optional[BarcodeType] = Field(default=None, nullable=True)
    
    sale_price: Optional[float] = Field(
        default=None, 
        ge=0,
        description="Precio final de venta al cliente, incluye IVA si aplica"
    )
    tax_rate: float = Field(default=0, nullable=False, ge=0)

    is_active: bool = Field(default=True, nullable=False)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    
    # Relaciones
    product: Optional["Product"] = Relationship(
        back_populates="presentations"
    )

    sale_items: List["SaleItem"] = Relationship(
        back_populates="product_presentation"
    )

    purchase_items: List["PurchaseItem"] = Relationship(
        back_populates="product_presentation"
    )

    supplier_presentations: List["SupplierProductPresentation"] = Relationship(
        back_populates="product_presentation"
    )

    mixed_components: List["SupplierProductPresentationComponent"] = Relationship(
        back_populates="product_presentation"
    )
    
    initial_load_items: List["InventoryInitialLoadItem"] = Relationship(
        back_populates="product_presentation"
    )