from pydantic import BaseModel, field_validator
from typing import Optional
from pydantic  import EmailStr
from sqlmodel import Field

from datetime import datetime, timezone
from app.utils.validardocumentos import validate_ruc_id


class CompanyBase(BaseModel):
    name: str
    document_id: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = Field(
        None,
        description="Correo electrónico de la persona",
        max_length=100,
    )

    @field_validator("document_id", mode="before")
    @classmethod
    def validate_document_id(cls, v):
        if v is None:
            return v

        if not isinstance(v, str):
            raise TypeError("El documento de identidad debe ser una cadena")

        # Solo llamamos la función.
        # Si es inválido, ella misma lanza ValueError
        # validate_ruc_id(v)

        return v


class CompanyCreate(CompanyBase):
    pass


class CompanyUpdate(BaseModel):
    name: Optional[str] = None
    document_id: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = Field(
        None,
        description="Correo electrónico de la persona",
        max_length=100,
    )

    @field_validator("document_id", mode="before")
    @classmethod
    def validate_document_id(cls, v):
        if v is None:
            return v

        if not isinstance(v, str):
            raise TypeError("El documento de identidad debe ser una cadena")

        # Solo llamamos la función.
        # Si es inválido, ella misma lanza ValueError
        # validate_ruc_id(v)

        return v


class CompanyRead(CompanyBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class CompanySummary(BaseModel):
    id: int
    name: str
    document_id: Optional[str] = None

    class Config:
        from_attributes = True