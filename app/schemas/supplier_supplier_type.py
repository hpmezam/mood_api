from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.supplier import SupplierSummary
from app.schemas.supplier_type import SupplierTypeRead


class SupplierSupplierTypeBase(BaseModel):
    """
    Esquema base de asociación entre proveedor y tipo de proveedor.
    """

    supplier_id: int = Field(..., description="ID del proveedor")
    supplier_type_id: int = Field(..., description="ID del tipo de proveedor")


class SupplierSupplierTypeCreate(SupplierSupplierTypeBase):
    """
    Esquema para crear una asociación proveedor-tipo.
    """
    pass


class SupplierSupplierTypeRead(BaseModel):
    """
    Esquema de lectura de asociación proveedor-tipo.
    """

    id: int
    supplier_id: int
    supplier_type_id: int
    is_active: bool
    created_at: datetime
    supplier: Optional[SupplierSummary] = None
    supplier_type: Optional[SupplierTypeRead] = None

    model_config = ConfigDict(from_attributes=True)


class SupplierSupplierTypeStatusToggleResponse(BaseModel):
    """
    Respuesta para activación o desactivación de una asociación.
    """

    message: str
    is_active: bool


class SupplierSupplierTypeDeleteResponse(BaseModel):
    """
    Respuesta de confirmación al eliminar una asociación.
    """

    message: str