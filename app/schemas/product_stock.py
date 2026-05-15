from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.product import ProductSummary


class ProductStockBase(BaseModel):
    sucursal_id: int = Field(..., description="ID de la sucursal")
    product_id: int = Field(..., description="ID del producto")
    inventory_bucket_id: int = Field(..., description="ID del bucket de inventario")


class ProductStockRead(ProductStockBase):
    id: int
    quantity_base: Decimal = Field(..., description="Stock actual en unidad base")
    avg_cost: Optional[Decimal] = Field(
        default=None,
        description="Costo promedio en unidad base",
    )
    min_stock: Optional[Decimal] = Field(default=None, description="Stock mínimo aceptable")
    reorder_point: Optional[Decimal] = Field(default=None, description="Punto de reposición")
    reorder_quantity: Optional[Decimal] = Field(default=None, description="Cantidad sugerida de reposición")
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProductStockWithProductRead(ProductStockRead):
    product: Optional[ProductSummary] = None


class ProductStockSummaryRow(BaseModel):
    id: int
    sucursal_id: int
    product_id: int
    product_name: str
    base_unit: str

    inventory_bucket_id: int
    inventory_bucket_name: str
    inventory_bucket_code: str

    quantity_base: Decimal
    avg_cost: Optional[Decimal] = None
    min_stock: Optional[Decimal] = None
    reorder_point: Optional[Decimal] = None
    reorder_quantity: Optional[Decimal] = None
    updated_at: Optional[datetime] = None


class ProductStockListResponse(BaseModel):
    items: list[ProductStockSummaryRow]
    total: int
    
    
class ProductStockConfigUpdate(BaseModel):
    min_stock: Optional[Decimal] = None
    reorder_point: Optional[Decimal] = None
    reorder_quantity: Optional[Decimal] = None