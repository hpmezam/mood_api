from datetime import datetime, timezone
from typing import Optional, TYPE_CHECKING, List

from sqlalchemy import Column, DateTime
from sqlmodel import Field, Relationship, SQLModel


if TYPE_CHECKING:
    from app.models.person import Person
    from app.models.company import Company
    from app.models.purchase import Purchase
    from app.models.supplier_supplier_type import SupplierSupplierType
    from app.models.supplier_product_presentation import SupplierProductPresentation


class Supplier(SQLModel, table=True):
    """
    Representa un proveedor del sistema.

    Un proveedor puede estar asociado a una persona o a una empresa,
    pero nunca a ambas al mismo tiempo.
    """

    id: Optional[int] = Field(default=None, primary_key=True)

    person_id: Optional[int] = Field(
        default=None,
        foreign_key="person.id",
        index=True
    )

    company_id: Optional[int] = Field(
        default=None,
        foreign_key="company.id",
        index=True
    )

    supplier_code: str = Field(
        max_length=50,
        nullable=False,
        unique=True
    )

    is_company: bool = Field(default=False, nullable=False)
    is_active: bool = Field(default=True, nullable=False)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    # Relaciones
    person: Optional["Person"] = Relationship(back_populates="suppliers")

    company: Optional["Company"] = Relationship(back_populates="suppliers")

    purchases: List["Purchase"] = Relationship(back_populates="supplier")

    supplier_types_assoc: List["SupplierSupplierType"] = Relationship(
        back_populates="supplier",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )

    supplier_presentations: List["SupplierProductPresentation"] = Relationship(
        back_populates="supplier"
    )