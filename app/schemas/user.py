from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from app.schemas.person import PersonSummary
# ----------------------------
# Schema base (común)
# ----------------------------
class UserBase(BaseModel):
    username: Optional[str] = None
    person_id: Optional[int] = None


# ----------------------------
# Crear usuario
# ----------------------------
class UserCreate(UserBase):
    password: str   # password en claro (se hashea en el service)


# ----------------------------
# Actualizar usuario
# ----------------------------
class UserUpdate(BaseModel):
    username: Optional[str] = None
    password: Optional[str] = None


# ----------------------------
# Leer usuario
# ----------------------------
class UserRead(BaseModel):
    id: int
    username: Optional[str] = None
    created_at: datetime
    is_active: bool
    person: Optional[PersonSummary] = None


    class Config:
        from_attributes = True
# ----------------------------
# Resumen de usuario
class UserSummary(BaseModel):
    id: int
    username: str
    model_config = {"from_attributes": True}
