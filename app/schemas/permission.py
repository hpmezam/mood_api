from pydantic import BaseModel
from typing import Optional, List


# ----------------------------
# Base
# ----------------------------
class PermissionBase(BaseModel):
    code: str
    description: Optional[str] = None


# ----------------------------
# Crear
# ----------------------------
class PermissionCreate(PermissionBase):
    pass


# ----------------------------
# Actualizar
# ----------------------------
class PermissionUpdate(BaseModel):
    code: Optional[str] = None
    description: Optional[str] = None


# ----------------------------
# Leer
# ----------------------------
class PermissionRead(PermissionBase):
    id: int
    is_active: bool
    class Config:
        from_attributes = True
class PermissionSummary(BaseModel):
    id: int
    code: str
    description: Optional[str] = None
    is_active: bool

    class Config:
        from_attributes = True