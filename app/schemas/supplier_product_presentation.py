from datetime import datetime
from decimal import Decimal
from typing import Optional, List

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.summary import SupplierSummary, ProductPresentationSummary


class SupplierProductPresentationComponentBase(BaseModel):
    product_presentation_id: int
    component_quantity: Decimal = Field(gt=0)


class SupplierProductPresentationComponentCreate(SupplierProductPresentationComponentBase):
    pass


class SupplierProductPresentationComponentRead(BaseModel):
    id: int
    product_presentation: ProductPresentationSummary
    component_quantity: Decimal

    model_config = ConfigDict(from_attributes=True)


class SupplierProductPresentationBase(BaseModel):
    supplier_product_code: Optional[str] = Field(default=None, max_length=100)
    supplier_product_name: Optional[str] = Field(default=None, max_length=150)
    last_cost_without_tax: Optional[Decimal] = Field(default=None, ge=0)
    tax_rate: Decimal = Field(default=Decimal("0.00"), ge=0)
    is_mixed: bool = False


class SupplierProductPresentationCreate(SupplierProductPresentationBase):
    supplier_id: int
    product_presentation_id: Optional[int] = None
    components: List[SupplierProductPresentationComponentCreate] = []


class SupplierProductPresentationUpdate(BaseModel):
    product_presentation_id: Optional[int] = None
    supplier_product_code: Optional[str] = Field(default=None, max_length=100)
    supplier_product_name: Optional[str] = Field(default=None, max_length=150)
    last_cost_without_tax: Optional[Decimal] = Field(default=None, ge=0)
    tax_rate: Optional[Decimal] = Field(default=None, ge=0)
    is_mixed: Optional[bool] = None
    is_active: Optional[bool] = None
    components: Optional[List[SupplierProductPresentationComponentCreate]] = None


class SupplierProductPresentationRead(BaseModel):
    id: int
    supplier: SupplierSummary
    product_presentation: Optional[ProductPresentationSummary] = None
    supplier_product_code: Optional[str] = None
    supplier_product_name: Optional[str] = None
    last_cost_without_tax: Optional[Decimal] = None
    tax_rate: Decimal
    is_mixed: bool
    is_active: bool
    created_at: datetime
    components: List[SupplierProductPresentationComponentRead] = []

    model_config = ConfigDict(from_attributes=True)


class SupplierProductPresentationListItem(BaseModel):
    id: int
    supplier: SupplierSummary
    product_presentation: Optional[ProductPresentationSummary] = None
    supplier_product_code: Optional[str] = None
    supplier_product_name: Optional[str] = None
    last_cost_without_tax: Optional[Decimal] = None
    tax_rate: Decimal
    is_mixed: bool
    is_active: bool
    created_at: datetime
    components: List[SupplierProductPresentationComponentRead] = []

    model_config = ConfigDict(from_attributes=True)


class SupplierProductPresentationOptionComponent(BaseModel):
    product_presentation_id: int
    product_id: int
    product_name: str
    presentation_name: str
    conversion_factor: Decimal
    component_quantity: Decimal

    model_config = ConfigDict(from_attributes=True)


class SupplierProductPresentationOption(BaseModel):
    id: int
    supplier_id: int
    product_presentation_id: Optional[int] = None
    product_id: Optional[int] = None
    product_name: Optional[str] = None
    presentation_name: Optional[str] = None
    conversion_factor: Optional[Decimal] = None
    supplier_product_code: Optional[str] = None
    supplier_product_name: Optional[str] = None
    last_cost_without_tax: Optional[Decimal] = None
    tax_rate: Decimal
    is_mixed: bool
    components: List[SupplierProductPresentationOptionComponent] = []

    model_config = ConfigDict(from_attributes=True)