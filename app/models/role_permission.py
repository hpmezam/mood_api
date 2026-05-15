from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, TYPE_CHECKING
from datetime import datetime, timezone

if TYPE_CHECKING:
    from app.models.permission import Permission
    from app.models.role import Role

class RolePermission(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    permission_id: int = Field(foreign_key="permission.id")
    role_id: int = Field(foreign_key="role.id")
    assigned_by: int = Field(foreign_key="user.id")
    assigned_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    revoked_at: Optional[datetime] = None
    is_active: bool = True

    # Relaciones
    permission: Optional["Permission"] = Relationship(back_populates="roles")
    role: Optional["Role"] = Relationship(back_populates="permissions")
    