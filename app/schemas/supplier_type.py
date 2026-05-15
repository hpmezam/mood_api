from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class SupplierTypeBase(BaseModel):
    """
    Esquema base para tipo de proveedor.
    """

    name: str = Field(..., max_length=100, description="Nombre del tipo de proveedor")
    description: Optional[str] = Field(
        default=None,
        max_length=255,
        description="Descripción opcional del tipo de proveedor"
    )


class SupplierTypeCreate(SupplierTypeBase):
    """
    Esquema para creación de tipo de proveedor.
    """
    pass


class SupplierTypeRead(SupplierTypeBase):
    """
    Esquema de lectura de tipo de proveedor.
    """

    id: int
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SupplierTypeUpdate(BaseModel):
    """
    Esquema para actualización parcial de tipo de proveedor.
    """

    name: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = Field(default=None, max_length=255)
    is_active: Optional[bool] = None

    model_config = ConfigDict(from_attributes=True)


class SupplierTypeStatusToggleResponse(BaseModel):
    """
    Respuesta al activar o desactivar un tipo de proveedor.
    """

    message: str
    is_active: bool