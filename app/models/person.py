from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List, TYPE_CHECKING
from datetime import datetime, timezone

from app.models.supplier import Supplier

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.sucursal import Sucursal

class Person(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    first_name: str
    last_name: str
    document_id: str = Field(
        index=True,
        unique=True,
        nullable=False,
        min_length=10,
        max_length=13,
        description="Número de cédula"
    )
    email: Optional[str] = Field(index=True, unique=True)
    phone: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = Field(default=True)
    # Relaciones
    users: List["User"] = Relationship(back_populates="person")
    sucursales: List["Sucursal"] = Relationship(back_populates="owner")
    suppliers: List["Supplier"] = Relationship(back_populates="person")