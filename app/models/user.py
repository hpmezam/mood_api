from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List, TYPE_CHECKING
from datetime import datetime, timezone


if TYPE_CHECKING:
    from app.models.person import Person
    from app.models.user_sucursal import UserSucursal
    from app.models.purchase import Purchase

class User(SQLModel, table=True):
    """
    Usuario del sistema.
    
    - Representa una identidad GLOBAL.
    - Puede actuar en una o varias sucursales.
    - Puede ser superadministrador (control total del sistema).
    """
    id: Optional[int] = Field(default=None, primary_key=True)
    
    username: str = Field(index=True, unique=True)
    hashed_password: str
    
    is_superadmin: bool = Field(default=False)
    is_active: bool = Field(default=True)
    
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relaciones
    person_id: Optional[int] = Field(default=None, foreign_key="person.id")
    person: "Person" = Relationship(back_populates="users")
    
    user_sucursales: List["UserSucursal"] = Relationship(
        back_populates="user"
    )

