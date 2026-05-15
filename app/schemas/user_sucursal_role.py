from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone

from app.schemas.role import RoleSummary
from app.schemas.sucursal import SucursalSummary
from app.schemas.user import UserCreate, UserSummary
# ----------------------------
# Schema base (común)
# ----------------------------
class UserSucursalRoleBase(BaseModel):
    user_sucursal_id: int
    role_id: int    
# ----------------------------
# Schema para creación
# ----------------------------
class UserSucursalRoleCreate(UserSucursalRoleBase):
    pass
# ----------------------------
# Schema para actualización
# ----------------------------
class UserSucursalRoleUpdate(UserSucursalRoleBase):
    pass
# ----------------------------
# Schema para lectura
# ----------------------------
class UserSucursalRoleRead(BaseModel):
    id: int
    user_sucursal_id: int
    is_active: bool
    assigned_at: datetime
    revoked_at: Optional[datetime] = None
    role: RoleSummary

    class Config:
        orm_mode = True
class UserSucursalRoleReadList(BaseModel):
    id: int
    user_sucursal_id: int
    user: UserSummary
    sucursal: SucursalSummary
    role: RoleSummary
    is_active: bool
    assigned_at: datetime
    revoked_at: Optional[datetime] = None

    class Config:
        orm_mode = True

class USRRead(BaseModel):
    id: int
    user_sucursal_id: int
    role_id: int
    assigned_at: datetime
    revoked_at: Optional[datetime] = None
    is_active: bool

class UserSucursalRoleCreateWithAssignments(BaseModel):
    user: UserCreate
    sucursal_id: Optional[int] = None
    role_id: int
    
class UserUpdateMini(BaseModel):
    username: Optional[str] = None
    password: Optional[str] = None  # si quieres permitir cambiar clave

class UserSucursalRoleUpdateWithAssignments(BaseModel):
    user: Optional[UserUpdateMini] = None
    role_id: Optional[int] = None
    sucursal_id: Optional[int] = None  # solo superadmin
    is_active: Optional[bool] = None