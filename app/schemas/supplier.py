from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.company import CompanySummary
from app.schemas.person import PersonSummary
from app.schemas.supplier_type import SupplierTypeRead


class SupplierBase(BaseModel):
    """
    Esquema base de proveedor.
    """

    person_id: Optional[int] = Field(default=None, description="ID de la persona asociada")
    company_id: Optional[int] = Field(default=None, description="ID de la empresa asociada")
    is_company: bool = Field(..., description="Indica si el proveedor corresponde a una empresa")
    is_active: bool = Field(default=True, description="Indica si el proveedor está activo")

    @model_validator(mode="after")
    def validate_supplier_owner(self):
        """
        Valida consistencia entre persona, empresa e is_company.
        """
        if self.is_company:
            if not self.company_id:
                raise ValueError("company_id es requerido cuando is_company=True")
            if self.person_id:
                raise ValueError("No debe enviar person_id cuando el proveedor es empresa")
        else:
            if not self.person_id:
                raise ValueError("person_id es requerido cuando is_company=False")
            if self.company_id:
                raise ValueError("No debe enviar company_id cuando el proveedor es persona")

        return self


class SupplierCreate(SupplierBase):
    """
    Esquema para creación de proveedor.
    """

    supplier_type_ids: list[int] = Field(
        default_factory=list,
        description="Lista opcional de IDs de tipos de proveedor a asociar"
    )


class SupplierUpdate(BaseModel):
    """
    Esquema para actualización parcial de proveedor.
    """

    person_id: Optional[int] = None
    company_id: Optional[int] = None
    is_company: Optional[bool] = None
    is_active: Optional[bool] = None
    supplier_type_ids: Optional[list[int]] = None

    @model_validator(mode="after")
    def validate_supplier_owner(self):
        """
        Valida consistencia solo cuando los datos relevantes son enviados.
        """
        if self.is_company is None:
            return self

        if self.is_company:
            if not self.company_id:
                raise ValueError("company_id es requerido cuando is_company=True")
            if self.person_id:
                raise ValueError("No debe enviar person_id cuando el proveedor es empresa")
        else:
            if not self.person_id:
                raise ValueError("person_id es requerido cuando is_company=False")
            if self.company_id:
                raise ValueError("No debe enviar company_id cuando el proveedor es persona")

        return self


class SupplierSummary(BaseModel):
    """
    Esquema resumido de proveedor.
    """

    id: int
    supplier_code: str
    is_company: bool

    model_config = ConfigDict(from_attributes=True)


class SupplierRead(BaseModel):
    """
    Esquema detallado de lectura de proveedor.
    """

    id: int
    person: Optional[PersonSummary] = None
    company: Optional[CompanySummary] = None
    supplier_code: str
    is_company: bool
    is_active: bool
    created_at: datetime
    supplier_types: list[SupplierTypeRead] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class SupplierStatusToggleResponse(BaseModel):
    """
    Respuesta al activar o desactivar un proveedor.
    """

    message: str
    is_active: bool


class SupplierDeleteResponse(BaseModel):
    """
    Respuesta de confirmación al eliminar un proveedor.
    """

    message: str