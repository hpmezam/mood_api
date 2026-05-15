from pydantic import BaseModel, Field, ConfigDict, model_validator
from typing import List, Optional
from enum import Enum
from decimal import Decimal
from datetime import datetime

from app.schemas.summary import (
    SupplierSummary,
    SucursalSummary,
    UserSummary,
)
from app.utils.payment import PaymentMethod


class PurchaseStatus(str, Enum):
    DRAFT = "DRAFT"
    RECEIVED = "RECEIVED"
    CANCELLED = "CANCELLED"


class PurchaseItemCreate(BaseModel):
    supplier_product_presentation_id: Optional[int] = None
    product_presentation_id: Optional[int] = None
    inventory_bucket_id: int

    packages_qty: Decimal = Field(default=Decimal("0"), ge=0)
    units_qty: Decimal = Field(default=Decimal("0"), ge=0)

    unit_cost_without_tax: Decimal = Field(gt=0)

    discount_rate: Optional[Decimal] = Field(default=None, ge=0)
    discount_amount: Optional[Decimal] = Field(default=None, ge=0)
    
    @model_validator(mode="after")
    def validate_quantities(self):
        if self.packages_qty <= 0 and self.units_qty <= 0:
            raise ValueError("Debe ingresar packages_qty o units_qty mayor a 0")
        return self
    
    @model_validator(mode="after")
    def validate_discount(self):
        rate = self.discount_rate or Decimal("0")
        amount = self.discount_amount or Decimal("0")

        # Priorizar descuento porcentual
        if rate > 0 and amount > 0:
            self.discount_amount = Decimal("0")

        return self


class PurchaseCreate(BaseModel):
    supplier_id: int
    payment_method: PaymentMethod
    invoice_number: Optional[str] = None
    authorization_code: Optional[str] = None
    purchase_date: Optional[datetime] = None
    purchase_items: List[PurchaseItemCreate]


class PurchaseReadItem(BaseModel):
    id: int
    supplier_product_presentation_id: Optional[int] = None
    product_presentation_id: Optional[int] = None
    inventory_bucket_id: int

    packages_qty: Decimal
    units_qty: Decimal

    quantity: Decimal
    conversion_factor: Decimal
    total_base_units: Decimal

    supplier_product_code: Optional[str] = None
    supplier_product_name: Optional[str] = None

    unit_cost_without_tax: Decimal

    # DESCUENTO
    discount_rate: Decimal
    discount_amount: Decimal

    tax_rate: Decimal
    unit_tax_amount: Decimal
    unit_cost_with_tax: Decimal

    subtotal_without_tax: Decimal
    subtotal_after_discount: Decimal

    tax_amount: Decimal
    line_total: Decimal

    model_config = ConfigDict(from_attributes=True)
    


class PurchaseRead(BaseModel):
    id: int
    supplier: SupplierSummary
    sucursal: SucursalSummary
    total_amount: Decimal
    status: PurchaseStatus
    purchase_items: List[PurchaseReadItem]

    purchase_date: Optional[datetime] = None
    created_at: Optional[datetime] = None
    created_user: Optional[UserSummary] = None

    subtotal_0: Optional[Decimal] = None
    subtotal_taxable: Optional[Decimal] = None
    subtotal: Optional[Decimal] = None
    tax_total: Optional[Decimal] = None

    invoice_number: Optional[str] = None
    authorization_code: Optional[str] = None
    payment_method: Optional[PaymentMethod] = None

    model_config = ConfigDict(from_attributes=True)


class PurchaseListItem(BaseModel):
    id: int
    purchase_date: datetime
    status: PurchaseStatus
    total_amount: Decimal
    items_count: int = 0

    supplier: SupplierSummary
    sucursal: SucursalSummary
    created_user: Optional[UserSummary] = None

    invoice_number: Optional[str] = None
    payment_method: Optional[PaymentMethod] = None

    model_config = ConfigDict(from_attributes=True)


class PurchaseSearch(BaseModel):
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    status: Optional[PurchaseStatus] = None
    skip: int = 0
    limit: int = 10