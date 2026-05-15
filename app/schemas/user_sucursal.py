from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.schemas.sucursal import SucursalSummary
from app.schemas.user import UserSummary
from app.schemas.person import PersonSummary


class UserSucursalBase(BaseModel):
    user_id: int
    sucursal_id: int
    is_active: bool = True


class UserSucursalCreate(UserSucursalBase):
    pass


class UserSucursalUpdate(BaseModel):
    user_id: Optional[int] = None
    sucursal_id: Optional[int] = None
    is_active: Optional[bool] = None


class UserSucursalRead(BaseModel):
    id: int
    user_id: int
    sucursal_id: int
    assigned_at: datetime
    unassigned: Optional[datetime] = None
    is_active: bool

    user: Optional[UserSummary] = None
    sucursal: Optional[SucursalSummary] = None

    model_config = ConfigDict(from_attributes=True)


class RoleSummaryRead(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class UserWithRolesRead(BaseModel):
    user_sucursal_id: int
    user_id: int
    username: str
    full_name: str
    is_active: bool
    roles: list[RoleSummaryRead]


class UsersBySucursalWithRolesRead(BaseModel):
    sucursal: Optional[SucursalSummary] = None
    usuarios: list[UserWithRolesRead]


class UserProfileUpdate(BaseModel):
    username: str
    first_name: str
    last_name: str
    role_id: Optional[int] = None