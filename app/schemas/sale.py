from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from decimal import Decimal
import enum


class PaymentMethod(enum.Enum):
    EFECTIVO = "EFECTIVO"
    TRANSFERENCIA = "TRANSFERENCIA"


# =========================
# CREATE / UPDATE
# =========================
class SaleItemBase(BaseModel):
    product_presentation_id: int
    quantity: int


class SaleItemCreate(SaleItemBase):
    pass


class SaleCreate(BaseModel):
    payment_method: PaymentMethod = Field(default=PaymentMethod.EFECTIVO)
    sale_items: List[SaleItemCreate]


class SaleUpdate(BaseModel):
    user_sucursal_id: Optional[int] = None
    sale_items: Optional[List[SaleItemCreate]] = None


# =========================
# DETAIL RESPONSE
# =========================
class SaleDetailItemResponse(BaseModel):
    id: int

    product_presentation_id: int
    product_id: int
    product_name: str
    presentation_name: str

    quantity: Decimal
    conversion_factor: Decimal
    total_base_units: Decimal

    unit_price_without_tax: Decimal
    tax_rate: Decimal
    unit_tax_amount: Decimal
    unit_price_with_tax: Decimal

    subtotal_without_tax: Decimal
    tax_amount: Decimal
    subtotal: Decimal
    
    model_config = ConfigDict(from_attributes=True)


class SaleSummaryResponse(BaseModel):
    subtotal_0: Decimal
    subtotal_15: Decimal
    tax_15: Decimal
    total: Decimal
    
    model_config = ConfigDict(from_attributes=True)


class SaleResponse(BaseModel):
    id: int
    sale_date: datetime
    total_amount: Decimal
    payment_method: str
    sale_items: List[SaleDetailItemResponse]
    summary: SaleSummaryResponse
    model_config = ConfigDict(from_attributes=True)


# =========================
# LIST RESPONSE
# =========================
class SaleResume(BaseModel):
    id: int
    sale_date: datetime
    total_amount: Decimal
    payment_method: str
    items_count: int

    model_config = ConfigDict(from_attributes=True)


class SaleSearch(BaseModel):
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    skip: int = 0
    limit: int = 10