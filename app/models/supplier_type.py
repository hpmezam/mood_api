from datetime import datetime, timezone
from typing import List, Optional, TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel


if TYPE_CHECKING:
    from app.models.supplier_supplier_type import SupplierSupplierType


class SupplierType(SQLModel, table=True):
    """
    Catálogo de tipos de proveedor.

    Permite clasificar proveedores según su naturaleza comercial,
    por ejemplo: bebidas, lácteos, harinas, empaques, etc.
    """

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True, nullable=False, max_length=100)
    description: Optional[str] = Field(default=None, max_length=255)
    is_active: bool = Field(default=True, nullable=False)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Relaciones
    suppliers_assoc: List["SupplierSupplierType"] = Relationship(
        back_populates="supplier_type"
    )