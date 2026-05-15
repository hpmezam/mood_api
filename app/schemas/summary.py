from pydantic import BaseModel, ConfigDict, computed_field
from typing import Optional
from decimal import Decimal


class CompanySummary(BaseModel):
    name: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


class PersonSummary(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


class SupplierSummary(BaseModel):
    id: int
    supplier_code: Optional[str] = None
    is_company: bool
    company: Optional[CompanySummary] = None
    person: Optional[PersonSummary] = None

    model_config = ConfigDict(from_attributes=True)

    @computed_field
    @property
    def display_name(self) -> str:
        if self.is_company and self.company:
            return self.company.name or "Empresa"
        if self.person:
            return f"{self.person.first_name or ''} {self.person.last_name or ''}".strip() or "Persona"
        return "Proveedor"


class ProductSummary(BaseModel):
    id: int
    name: str
    base_unit: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


class ProductPresentationSummary(BaseModel):
    id: int
    name: str
    conversion_factor: Decimal
    use_for_purchase: bool
    use_for_sale: bool
    is_default_for_purchase: bool
    is_default_for_sale: bool
    barcode: Optional[str] = None
    sale_price: Optional[Decimal] = None
    tax_rate: Decimal
    is_active: bool
    product: Optional[ProductSummary] = None

    model_config = ConfigDict(from_attributes=True)


class SucursalSummary(BaseModel):
    id: int
    name: str
    model_config = ConfigDict(from_attributes=True)


class UserSummary(BaseModel):
    id: int
    username: str
    model_config = ConfigDict(from_attributes=True)