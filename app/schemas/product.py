from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.utils.product import ProductType, BaseUnit


class ProductBase(BaseModel):
    """
    Esquema base de producto.

    Contiene los atributos compartidos entre los esquemas
    de creación, lectura y actualización.
    """

    name: str = Field(..., max_length=100, description="Nombre del producto")
    description: Optional[str] = Field(
        default=None,
        description="Descripción opcional del producto"
    )
    product_type: ProductType = Field(
        ...,
        description="Tipo de producto: PRODUCIDO o COMPRADO"
    )
    base_unit: BaseUnit = Field(
        ...,
        description="Unidad base de manejo del producto, por ejemplo: UNIT, KG, GRAM, LITER, ML"
    )
    is_sellable: bool = Field(
        default=False,
        description="Indica si el producto puede venderse"
    )
    is_usable_in_production: bool = Field(
        default=False,
        description="Indica si el producto puede consumirse en procesos de producción"
    )
    is_active: bool = Field(
        default=True,
        description="Indica si el producto está activo"
    )


class ProductCreate(ProductBase):
    """
    Esquema para la creación de productos.
    """
    pass


class ProductUpdate(BaseModel):
    """
    Esquema para la actualización parcial de productos.
    Todos los campos son opcionales.
    """

    name: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = None
    product_type: Optional[ProductType] = None
    base_unit: Optional[BaseUnit] = None
    is_sellable: Optional[bool] = None
    is_usable_in_production: Optional[bool] = None
    is_active: Optional[bool] = None


class ProductRead(ProductBase):
    """
    Esquema de salida para lectura de productos.
    """

    id: int
    created_at: datetime
    stock: Optional[float] = Field(
        default=None,
        description="Stock actual del producto en una sucursal específica, cuando aplique"
    )

    model_config = ConfigDict(from_attributes=True)


class ProductSummary(BaseModel):
    """
    Esquema resumido de producto.
    """

    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class ProductStatusToggleResponse(BaseModel):
    """
    Respuesta al activar o desactivar un producto.
    """

    message: str
    is_active: bool
    
class ProductOption(BaseModel):
    """
    Esquema liviano para selects y autocompletes de productos.
    """

    id: int
    name: str
    base_unit: BaseUnit

    model_config = ConfigDict(from_attributes=True)
    
class ProductPaginationResponse(BaseModel):
    """
    Respuesta paginada para productos.
    """
    items: List[ProductRead]
    total: int