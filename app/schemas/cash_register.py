# schemas/cash_register.py
from pydantic import BaseModel
from decimal import Decimal
from datetime import datetime
from typing import Optional, List
from app.models.cash_register import CashRegisterStatus
from app.models.user import User
from app.models.cash_register import OpeningCashSource, CashRegisterMovementType
import enum
    
class CashRegisterOpen(BaseModel):
    opening_cash: Decimal = Decimal("0.00")
    opening_cash_source: OpeningCashSource = OpeningCashSource.MANUAL

    opening_notes: Optional[str] = None
    
class CashRegisterClose(BaseModel):
    actual_cash: Decimal
    expected_transfer: Decimal = Decimal("0.00")

    cash_left_for_next_session: Decimal = Decimal("0.00")
    cash_removed: Decimal = Decimal("0.00")

    closing_notes: Optional[str] = None
    
class CashRegisterListItem(BaseModel):
    id: int
    register_code: str

    opened_at: datetime
    closed_at: Optional[datetime]

    total_expected: Decimal
    actual_cash: Optional[Decimal]
    difference: Decimal

    status: CashRegisterStatus

    user_sucursal_id: int
    sucursal_id: int

    model_config = {"from_attributes": True}

    
class CashRegisterRead(BaseModel):
    id: int
    register_code: str

    opened_at: datetime
    closed_at: Optional[datetime]

    opening_cash: Decimal
    opening_cash_source: OpeningCashSource

    expected_cash: Decimal
    expected_transfer: Decimal
    total_expected: Decimal

    actual_cash: Optional[Decimal]
    difference: Decimal

    cash_left_for_next_session: Decimal
    cash_removed: Decimal

    opening_notes: Optional[str]
    closing_notes: Optional[str]

    status: CashRegisterStatus

    user_sucursal_id: int
    sucursal_id: int

    model_config = {"from_attributes": True}
    
class CashRegisterPreview(BaseModel):
    sucursal_id: int

    opened_at: datetime
    status: CashRegisterStatus

    expected_cash: Decimal
    expected_transfer: Decimal
    total_expected: Decimal

    total_sales: int
    
class CashRegisterMovementRead(BaseModel):
    id: int
    description: str
    amount: Decimal
    movement_type: CashRegisterMovementType
    created_at: datetime

    model_config = {"from_attributes": True}
    
class CashRegisterUpdate(BaseModel):
    opening_cash: Optional[Decimal] = None
    actual_cash: Optional[Decimal] = None
    notes: Optional[str] = None

class CashRegisterSalesSummary(BaseModel):
    cash: Decimal
    transfer: Decimal
    total: Decimal


class CashRegisterMovementsSummary(BaseModel):
    income: Decimal
    expense: Decimal
    withdrawal: Decimal
    total: Decimal


class CashRegisterJourneySummaryResponse(BaseModel):
    sales: CashRegisterSalesSummary
    movements: CashRegisterMovementsSummary
    
class CashRegisterExpectedCashResponse(BaseModel):
    opening_cash: Decimal

    sales_cash: Decimal

    income: Decimal
    expense: Decimal
    withdrawal: Decimal

    expected_cash: Decimal
    
class CashRegisterHistoryResponse(BaseModel):
    id: int
    code: str

    cashier: str

    opened_at: datetime
    closed_at: Optional[datetime]

    opening_amount: Decimal
    expected_cash: Decimal
    counted_cash: Optional[Decimal]

    difference: Decimal
    status: CashRegisterStatus

    class Config:
        from_attributes = True