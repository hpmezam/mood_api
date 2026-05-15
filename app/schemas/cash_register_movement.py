# schemas/cash_register_movement.py
from pydantic import BaseModel
from decimal import Decimal
from datetime import datetime
from typing import Optional
import enum
from app.models.cash_register_movement import CashRegisterMovementType


# ─── INPUT ───
class CashRegisterMovementCreate(BaseModel):
    description: str
    amount: Decimal
    movement_type: CashRegisterMovementType
    reference_number: Optional[str] = None

# ─── RESPONSE ───
class CashRegisterMovementRead(BaseModel):
    id: int
    description: str
    amount: Decimal
    movement_type: CashRegisterMovementType
    created_at: datetime

    model_config = {"from_attributes": True}