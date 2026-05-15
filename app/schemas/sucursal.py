from pydantic import BaseModel, ConfigDict, validator

from typing import Optional
from datetime import datetime

from app.schemas.person import PersonSummary
from app.schemas.role import RoleSummary
from pydantic import BaseModel, validator
from typing import Optional
import re

# ----------------------------
# Validaciones comunes
# ----------------------------
class SucursalValidations(BaseModel):
    name: str
    address: str
    phone: Optional[str] = None
    @validator("name")
    def name_valid(cls, v):
        if v is not None and (len(v) < 3 or len(v) > 100):
            raise ValueError("El nombre debe tener entre 3 y 100 caracteres")
        return v

    @validator("phone")
    def phone_valid(cls, v):
        if v is not None:
            pattern = r"^\+?\d{7,15}$"
            if not re.match(pattern, v):
                raise ValueError("El teléfono no tiene un formato válido")
        return v

# ----------------------------
# Schema base (común)
# ----------------------------
class SucursalBase(SucursalValidations):
    owner_person_id: Optional[int] = None
    
# ----------------------------
# Schema para creación
# ----------------------------
class SucursalCreate(SucursalBase):
    pass
# ----------------------------
# Schema para actualización
# ----------------------------
class SucursalUpdate(SucursalValidations):
    name: str
    address: Optional[str] = None
    phone: Optional[str] = None
# ----------------------------
# Schema para lectura
# ----------------------------
class SucursalRead(BaseModel):
    id: int
    name: str
    address: str
    phone: Optional[str] = None
    created_at: datetime
    is_active: bool
    owner: Optional[PersonSummary] = None
    class Config:
        orm_mode = True

# ----------------------------
# Schema para resumen
class SucursalSummary(BaseModel):
    id: int
    name: str
    model_config = ConfigDict(from_attributes=True)


class Rol(BaseModel):
    id: int
    name: str
    
class UsuarioSucursal(BaseModel):
    user_sucursal_id: int
    user_id: int
    username: str
    full_name: str
    rol: Rol | None
    is_active: bool
    
class UsuariosPorSucursal(BaseModel):
    sucursal: dict
    usuarios: list[UsuarioSucursal]
    
class UserSucursalRead(BaseModel):
    username: str
    first_name: str
    last_name: str
    is_active: bool
    
class RoleSucursalRead(BaseModel):
    role_name: str
    sucursal_name: str
class UserSucursalReadWithRoles(UserSucursalRead):
    sucursal: SucursalSummary
    roles: RoleSummary