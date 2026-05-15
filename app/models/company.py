from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List, TYPE_CHECKING

from datetime import datetime, timezone
if TYPE_CHECKING:
    from app.models.supplier import Supplier
class Company(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)
    document_id  : Optional[str] = Field(default=None, unique=True)
    phone: Optional[str] = None
    email: Optional[str] = Field(index=True, unique=True)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    # Relaciones
    suppliers: List["Supplier"] = Relationship(back_populates="company")