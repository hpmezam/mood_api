from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from app.schemas.permission import PermissionSummary
from app.schemas.role import RoleSummary


# ----------------------------
# Base
# ----------------------------
class RolePermissionBase(BaseModel):
    role_id: int
    permission_id: int


# ----------------------------
# Asignar permiso a rol
# ----------------------------
class RolePermissionCreate(RolePermissionBase):
    pass

# ----------------------------
# Revocar permiso
# ----------------------------
class RolePermissionRevoke(BaseModel):
    revoked_at: Optional[datetime] = None
    is_active: Optional[bool] = False


# ----------------------------
# Leer
# ----------------------------
class RolePermissionRead(BaseModel):
    id: int
    assigned_by: int
    assigned_at: datetime
    revoked_at: Optional[datetime]
    is_active: bool
    role: RoleSummary
    permission: Optional[PermissionSummary] = None


    class Config:
        from_attributes = True

class RolePermissionList(BaseModel):
    role: RoleSummary
    permissions: list[PermissionSummary]
    
    class Config:
        from_attributes = True
# ----------------------------
# Permiso con flag assigned (para checklist)
# ----------------------------
class PermissionWithAssigned(BaseModel):
    id: int
    code: str
    assigned: bool
    role_permission_id: int | None = None

    class Config:
        from_attributes = True


# ----------------------------
# Rol con todos los permisos (asignados y no asignados)
# ----------------------------
class RoleWithAllPermissions(BaseModel):
    permissions: list[PermissionWithAssigned]

    class Config:
        from_attributes = True