from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, timezone
# ----------------------------
# Schema base (común)
# ----------------------------
class UserSucursalPermissionBase(BaseModel):
    user_sucursal_id: int
    permission_id: int
    is_active: bool = True
    expires_at: Optional[datetime] = None
# ----------------------------
# Schema para creación
# ----------------------------
class UserSucursalPermissionCreate(UserSucursalPermissionBase):
    assigned_by: int
# ----------------------------
# Schema para actualización
# ----------------------------  
class UserSucursalPermissionUpdate(UserSucursalPermissionBase):
    pass
# ----------------------------
# Schema para lectura   
# ----------------------------
class UserSucursalPermissionRead(UserSucursalPermissionBase):
    id: int
    assigned_at: datetime
    revoked_at: Optional[datetime] = None

    class Config:
        orm_mode = True
# ----------------------------
# Schema para revocación    
# ----------------------------
class UserSucursalPermissionRevoke(BaseModel):
    revoked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = False
    pass
