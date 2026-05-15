from pydantic import BaseModel
from typing import Optional
from datetime import datetime

# ----------------------------
# Base
# ----------------------------
class UserRoleBase(BaseModel):
    user_id: int
    role_id: int


# ----------------------------
# Asignar rol a usuario
# ----------------------------
class UserRoleCreate(UserRoleBase):
    assigned_by: int


# ----------------------------
# Actualizar asignación
# (revocar, activar, etc)
# ----------------------------
class UserRoleUpdate(BaseModel):
    revoked_at: Optional[datetime] = None
    is_active: Optional[bool] = None


# ----------------------------
# Leer asignación
# ----------------------------
class UserRoleRead(UserRoleBase):
    id: int
    assigned_by: int
    assigned_at: datetime
    revoked_at: Optional[datetime]
    is_active: bool

    class Config:
        from_attributes = True
