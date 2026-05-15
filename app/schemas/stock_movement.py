from pydantic import BaseModel, ConfigDict, Field, field_validator
from datetime import datetime
from typing import Optional
from decimal import Decimal

from app.utils.movement import MovementType, ReferenceType
from app.schemas.sucursal import SucursalSummary


class StockMovementBase(BaseModel):
    sucursal_id: int
    product_id: int
    
    source_bucket_id: Optional[int] = None
    target_bucket_id: Optional[int] = None
    
    reference_type: Optional[ReferenceType] = None
    reference_id: Optional[int] = None

    unit_cost_base: Optional[Decimal] = None
    total_cost: Optional[Decimal] = None

    notes: Optional[str] = None
    
class StockMovementCreate(StockMovementBase):
    quantity_base: Decimal
    movement_type: MovementType


class StockMovementUpdate(BaseModel):
    source_bucket_id: Optional[int] = None
    target_bucket_id: Optional[int] = None
    quantity_base: Optional[Decimal] = None
    movement_type: Optional[MovementType] = None
    reference_type: Optional[ReferenceType] = None
    reference_id: Optional[int] = None


class StockMovementRead(StockMovementBase):
    id: int

    sucursal: Optional[SucursalSummary] = None

    quantity_base: Decimal
    movement_type: MovementType

    user_sucursal_id: Optional[int] = None

    unit_cost_base: Optional[Decimal] = None
    total_cost: Optional[Decimal] = None

    notes: Optional[str] = None

    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StockMovementInput(BaseModel):
    product_id: int
    source_bucket_id: Optional[int] = None
    target_bucket_id: Optional[int] = None
    quantity_base: Decimal

    @field_validator("quantity_base")
    @classmethod
    def validate_quantity(cls, v):
        if v <= 0:
            raise ValueError("La cantidad debe ser mayor a 0")
        return v


class StockMovementAdjustmentInput(BaseModel):
    product_id: int
    source_bucket_id: Optional[int] = None
    target_bucket_id: Optional[int] = None
    quantity_base: Decimal

    @field_validator("quantity_base")
    @classmethod
    def validate_quantity(cls, v):
        if v == 0:
            raise ValueError("La cantidad debe ser diferente de 0")
        return v
    
class StockMovementTableRow(BaseModel):
    id: int
    created_at: datetime

    product_id: int
    product_name: str
    base_unit: str

    movement_type: MovementType
    direction: str  # "IN" | "OUT"

    quantity_base: Decimal
    
    source_bucket_id: Optional[int]
    source_bucket_name: Optional[str]
    source_bucket_code: Optional[str]
    
    target_bucket_id: Optional[int]
    target_bucket_name: Optional[str]
    target_bucket_code: Optional[str]

    reference_type: Optional[ReferenceType]
    reference_id: Optional[int]
    reference_label: Optional[str]

    username: Optional[str]
    sucursal_name: str
    
class StockMovementListResponse(BaseModel):
    items: list[StockMovementTableRow]
    total: int