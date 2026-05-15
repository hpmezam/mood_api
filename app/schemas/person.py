from pydantic import BaseModel, ConfigDict, EmailStr, field_serializer, field_validator
from typing import Optional
from datetime import datetime, timezone, timedelta
from sqlmodel import Field
from app.utils.datetime import to_ecuador_str
from app.utils.validardocumentos import validate_cedula_id
ECUADOR_TZ = timezone(timedelta(hours=-5))

# validadores comunes
class PersonValidations(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    document_id: Optional[str] = None
    email: Optional[EmailStr] = Field(
        None,
        description="Correo electrónico de la persona",
        max_length=100,
    )
    phone: Optional[str] = None
# Validadores seguros para Pydantic v2
    @field_validator("document_id", mode="before")
    @classmethod
    def validate_document_id(cls, v):
        if v is None:
            return v

        if not isinstance(v, str):
            raise TypeError("El documento de identidad debe ser una cadena")

        v = v.strip()

        # Solo llamamos la función
        validate_cedula_id(v)

        return v
    @field_validator("first_name", "last_name", mode="before")
    def name_valid(cls, v):
        if v is not None:
            if not isinstance(v, str):
                raise TypeError("El nombre y apellido deben ser cadenas")
            if len(v) < 2 or len(v) > 50:
                raise ValueError("El nombre y apellido deben tener entre 2 y 50 caracteres")
        return v
# ----------------------------
# Schema base (común)
# ----------------------------
class PersonBase(BaseModel):
    first_name: str
    last_name: str
    document_id: str
    email: Optional[EmailStr] = Field(
        None,
        description="Correo electrónico de la persona",
        max_length=100,
    )
    phone: Optional[str] = None
# ----------------------------
# Crear persona
# ----------------------------
class PersonCreate(PersonBase):
    pass


# ----------------------------
# Actualizar persona
# ----------------------------
class PersonUpdate(PersonValidations):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    document_id: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None


# ----------------------------
# Leer persona
# ----------------------------
class PersonRead(BaseModel):
    id: int
    first_name: str
    last_name: str
    document_id: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    created_at: datetime
    is_active: bool
    @field_serializer("created_at")
    def serialize_created_at(self, v: datetime) -> str:
        return to_ecuador_str(v)

    model_config = {"from_attributes": True}
# ----------------------------
# Resumen de persona
class PersonSummary(BaseModel):
    id: int
    first_name: str
    last_name: str
    document_id: str
    model_config = ConfigDict(from_attributes=True)