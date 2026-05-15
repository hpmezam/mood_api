from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum
from app.utils.inventory import InventoryInitialLoadStatus


# -------- Base --------
class InventoryInitialLoadBase(BaseModel):
    sucursal_id: Optional[int] = Field(
        default=None,
        description="Obligatorio para superadmin; se ignora para usuarios normales"
    )
    notes: Optional[str] = Field(default=None, max_length=255)


# -------- Create --------
class InventoryInitialLoadCreate(InventoryInitialLoadBase):
    pass


# -------- Update (opcional) --------
class InventoryInitialLoadUpdate(BaseModel):
    notes: Optional[str] = Field(default=None, max_length=255)


# -------- Read --------
class InventoryInitialLoadRead(BaseModel):
    id: int
    sucursal_id: int
    user_sucursal_id: int
    status: InventoryInitialLoadStatus
    load_date: datetime
    notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# -------- Read con items (si lo necesitas) --------
class InventoryInitialLoadReadWithItems(InventoryInitialLoadRead):
    items: List[dict] = []