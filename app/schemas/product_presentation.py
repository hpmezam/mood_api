from datetime import datetime
from typing import Optional
from typing import List

from pydantic import BaseModel, ConfigDict, Field

from app.models.product_presentation import BarcodeType
from app.schemas.product import ProductSummary


class ProductPresentationBase(BaseModel):
    """
    Esquema base para presentaciones de producto.
    """

    product_id: int = Field(..., description="ID del producto al que pertenece la presentación")
    name: str = Field(..., max_length=100, description="Nombre de la presentación")
    conversion_factor: float = Field(
        ...,
        gt=0,
        description="Cantidad de unidad base representada por esta presentación"
    )

    use_for_purchase: bool = Field(
        default=False,
        description="Indica si la presentación puede utilizarse en compras"
    )
    use_for_sale: bool = Field(
        default=True,
        description="Indica si la presentación puede utilizarse en ventas"
    )

    is_default_for_purchase: bool = Field(
        default=False,
        description="Indica si es la presentación predeterminada para compras"
    )
    is_default_for_sale: bool = Field(
        default=False,
        description="Indica si es la presentación predeterminada para ventas"
    )

    barcode: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Código de barras de la presentación"
    )
    barcode_type: Optional[BarcodeType] = Field(
        default=None,
        description="Tipo de código de barras"
    )

    sale_price: Optional[float] = Field(
        default=None,
        ge=0,
        description="Precio de venta de la presentación"
    )
    tax_rate: float = Field(
        default=0,
        ge=0,
        description="Tasa de impuesto aplicable"
    )

    is_active: bool = Field(
        default=True,
        description="Indica si la presentación se encuentra activa"
    )


class ProductPresentationCreate(ProductPresentationBase):
    """
    Esquema para registrar una nueva presentación de producto.
    """
    pass


class ProductPresentationUpdate(BaseModel):
    """
    Esquema para actualización parcial de una presentación.
    """

    name: Optional[str] = Field(default=None, max_length=100)
    conversion_factor: Optional[float] = Field(default=None, gt=0)

    use_for_purchase: Optional[bool] = None
    use_for_sale: Optional[bool] = None

    is_default_for_purchase: Optional[bool] = None
    is_default_for_sale: Optional[bool] = None

    barcode: Optional[str] = Field(default=None, max_length=100)
    barcode_type: Optional[BarcodeType] = None

    sale_price: Optional[float] = Field(default=None, ge=0)
    tax_rate: Optional[float] = Field(default=None, ge=0)

    is_active: Optional[bool] = None


class ProductPresentationRead(BaseModel):
    """
    Esquema detallado de lectura de una presentación.
    """

    id: int
    name: str
    conversion_factor: float

    use_for_purchase: bool
    use_for_sale: bool

    is_default_for_purchase: bool
    is_default_for_sale: bool

    barcode: Optional[str] = None
    barcode_type: Optional[BarcodeType] = None

    sale_price: Optional[float] = None
    tax_rate: float
    is_active: bool
    created_at: datetime

    product: ProductSummary

    model_config = ConfigDict(from_attributes=True)


class ProductPresentationSummary(BaseModel):
    """
    Esquema resumido de presentación.
    """

    id: int
    name: str
    conversion_factor: float
    use_for_purchase: bool
    use_for_sale: bool
    is_default_for_purchase: bool
    is_default_for_sale: bool
    barcode: Optional[str] = None
    barcode_type: Optional[BarcodeType] = None
    sale_price: Optional[float] = None
    tax_rate: float
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class ProductPresentationForSale(BaseModel):
    """
    Esquema simplificado para operaciones de venta.
    """

    id: int
    name: str
    conversion_factor: float
    sale_price: Optional[float] = None

    model_config = ConfigDict(from_attributes=True)


class ProductPresentationsByProduct(BaseModel):
    """
    Agrupa un producto con sus presentaciones.
    """

    product: ProductSummary
    presentations: list[ProductPresentationSummary]

    model_config = ConfigDict(from_attributes=True)


class ProductPresentationEnabled(BaseModel):
    """
    Esquema operativo para listados de presentaciones activas.
    """

    presentation_id: int
    product_name: str
    presentation_name: str
    conversion_factor: float
    sale_price: Optional[float] = None
    use_for_sale: bool
    use_for_purchase: bool


class ProductPresentationStatusToggleResponse(BaseModel):
    """
    Respuesta para activación o desactivación de presentaciones.
    """

    message: str
    is_active: bool
    
    
class ProductPresentationOption(BaseModel):
    id: int
    product_id: int
    name: str
    conversion_factor: float
    barcode: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
    
    
class ProductPresentationPurchaseOption(BaseModel):
    id: int
    label: str
    product_id: int
    product_name: str
    presentation_name: str
    conversion_factor: float
    is_default_for_purchase: bool
    tax_rate: float

class ProductPresentationPurchaseOptionListResponse(BaseModel):
    items: List[ProductPresentationPurchaseOption]
    total: int
    page: int
    page_size: int
    total_pages: int
    
class ProductPresentationSaleOption(BaseModel):
    id: int
    label: str
    product_id: int
    product_name: str
    presentation_name: str
    conversion_factor: float
    sale_price: float
    is_default_for_sale: bool
    tax_rate: float
    barcode: Optional[str] = None
    stock_base: float
    stock_available: float
    can_sell: bool


class ProductPresentationSaleOptionListResponse(BaseModel):
    items: List[ProductPresentationSaleOption]
    total: int
    page: int
    page_size: int
    total_pages: int
    
class ProductPresentationBarcodeResponse(BaseModel):
    presentation_id: int
    presentation_name: str
    barcode: str
    conversion_factor: float
    
    product_id: int
    product_name: str
    base_unit: str
    
    model_config = ConfigDict(from_attributes = True)