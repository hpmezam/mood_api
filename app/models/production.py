from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List, TYPE_CHECKING
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime

if TYPE_CHECKING:
    from app.models.user_sucursal import UserSucursal
    from app.models.production_consumption import ProductionConsumption
    from app.models.production_output import ProductionOutput


class Production(SQLModel, table=True):

    id: Optional[int] = Field(default=None, primary_key=True)

    user_sucursal_id: int = Field(
        foreign_key="usersucursal.id",
        nullable=False,
        index=True
    )

    production_date: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    notes: Optional[str] = Field(default=None, max_length=255)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    # Relaciones
    user_sucursal: Optional["UserSucursal"] = Relationship(
        back_populates="productions"
    )

    consumptions: List["ProductionConsumption"] = Relationship(
        back_populates="production",
         sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )

    outputs: List["ProductionOutput"] = Relationship(
        back_populates="production",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )