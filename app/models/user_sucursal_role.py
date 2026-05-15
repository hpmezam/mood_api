from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, TYPE_CHECKING
from datetime import datetime, timezone

if TYPE_CHECKING:
    from app.models.user_sucursal import UserSucursal
    from app.models.role import Role

class UserSucursalRole(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_sucursal_id: int = Field(foreign_key="usersucursal.id")
    role_id: int = Field(foreign_key="role.id")
    assigned_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    revoked_at: Optional[datetime] = None
    is_active: bool = True

    # Relaciones
    user_sucursal: Optional["UserSucursal"] = Relationship(back_populates="roles")
    role: Optional["Role"] = Relationship(back_populates="users")
