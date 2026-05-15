from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, TYPE_CHECKING
from datetime import datetime, timezone

if TYPE_CHECKING:
    from app.models.user_sucursal import UserSucursal
    from app.models.permission import Permission

class UserSucursalPermission(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_sucursal_id: int = Field(foreign_key="usersucursal.id")
    permission_id: int = Field(foreign_key="permission.id")
    assigned_by: int = Field(foreign_key="user.id")
    assigned_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None
    revoked_at: Optional[datetime] = None
    is_active: bool = True

    # Relaciones
    user_sucursal: Optional["UserSucursal"] = Relationship(
        back_populates="permissions"
    )
    permission: Optional["Permission"] = Relationship(back_populates="users")
