from datetime import datetime, timezone
from typing import Optional, TYPE_CHECKING

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, Relationship, SQLModel


if TYPE_CHECKING:
    from app.models.supplier import Supplier
    from app.models.supplier_type import SupplierType


class SupplierSupplierType(SQLModel, table=True):
    """
    Tabla de asociación entre proveedores y tipos de proveedor.

    Representa una relación muchos-a-muchos donde:
    - un proveedor puede pertenecer a varios tipos
    - un tipo puede estar asociado a varios proveedores
    """

    __table_args__ = (
        UniqueConstraint("supplier_id", "supplier_type_id", name="uq_supplier_supplier_type"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    supplier_id: int = Field(foreign_key="supplier.id", nullable=False, index=True)
    supplier_type_id: int = Field(foreign_key="suppliertype.id", nullable=False, index=True)
    is_active: bool = Field(default=True, nullable=False)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Relaciones
    supplier: Optional["Supplier"] = Relationship(back_populates="supplier_types_assoc")
    supplier_type: Optional["SupplierType"] = Relationship(back_populates="suppliers_assoc")