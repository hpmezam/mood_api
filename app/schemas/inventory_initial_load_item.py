from pydantic import BaseModel, Field
from typing import Optional
from decimal import Decimal
from typing import List


class InventoryInitialLoadItemBase(BaseModel):
    product_id: int = Field(..., description="ID del producto")
    product_presentation_id: int = Field(..., description="ID de la presentación del producto")
    inventory_bucket_id: int = Field(..., description="ID del bucket de inventario")
    quantity: Decimal = Field(..., gt=0, description="Cantidad de presentaciones")
    unit_cost_without_tax: Decimal = Field(..., ge=0, description="Costo unitario por presentación sin impuesto")


class InventoryInitialLoadItemCreate(InventoryInitialLoadItemBase):
    pass


class InventoryInitialLoadItemUpdate(BaseModel):
    inventory_bucket_id: Optional[int] = Field(
        default=None,
        description="ID del bucket de inventario"
    )
    quantity: Optional[Decimal] = Field(default=None, gt=0)
    unit_cost_without_tax: Optional[Decimal] = Field(default=None, ge=0)


class InventoryInitialLoadItemRead(BaseModel):
    id: int
    initial_load_id: int
    product_id: int
    product_presentation_id: int
    inventory_bucket_id: int
    quantity: Decimal
    conversion_factor: Decimal
    quantity_base: Decimal
    unit_cost_without_tax: Decimal
    total_cost: Decimal

    class Config:
        from_attributes = True

        
class InventoryInitialLoadItemTableRow(BaseModel):
    """
    Fila optimizada para la tabla de items del inventario inicial.
    """

    id: int
    product_id: int
    product_name: str
    product_presentation_id: int
    presentation_name: str
    barcode: str | None = None
    
    inventory_bucket_id: int
    inventory_bucket_name: str
    inventory_bucket_code: str
    
    quantity: Decimal
    conversion_factor: Decimal
    quantity_base: Decimal
    
    unit_cost_without_tax: Decimal
    total_cost: Decimal


class InventoryInitialLoadItemsTableResponse(BaseModel):
    """
    Respuesta optimizada para tabla con paginación y resumen.
    """

    items: List[InventoryInitialLoadItemTableRow]
    total: int = Field(..., description="Total de registros filtrados")
    total_valued_amount: Decimal = Field(
        ...,
        description="Valor total acumulado de la carga"
    )