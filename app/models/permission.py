from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.role_permission import RolePermission
    from app.models.user_sucursal_permission import UserSucursalPermission

class Permission(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(index=True, unique=True)
    description: Optional[str] = None
    is_active: bool = Field(default=True)
    # Relaciones
    roles: List["RolePermission"] = Relationship(back_populates="permission")
    users: List["UserSucursalPermission"] = Relationship(back_populates="permission")
