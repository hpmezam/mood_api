# routes/cash_register.py

from fastapi import APIRouter, HTTPException, Depends, status
from sqlmodel import Session
from typing import List
from app.db.session import get_db
from typing import Optional

from app.schemas.cash_register import CashRegisterOpen, CashRegisterClose
from app.schemas.cash_register_movement import CashRegisterMovementCreate
from app.services.cash_register_service import CashRegisterService

from app.utils.auth import get_current_user

router = APIRouter(
    prefix="/cash-registers", 
    tags=["Cash Register"], 
    dependencies=[Depends(get_current_user)]
)

@router.post("/open")
def open_cash_register(
    data: CashRegisterOpen,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    context = current_user["context"]
    
    if context["is_superadmin"]:
        raise HTTPException(400, "Superadmin no puede abrir caja")
    
    sucursal_id = context["sucursal"]["id"]
    user_id = current_user["user"].id
         
    service = CashRegisterService(db)
    return service.open_cash_register(
        user_id,
        sucursal_id,
        data
    )

@router.get("/current")
def get_current_cash_register(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    service = CashRegisterService(db)

    return service.get_current(
        sucursal_id=current_user["context"]["sucursal"]["id"]
    )

@router.get("/current/session")
def get_current_session(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    context = current_user["context"]
    
    if context["is_superadmin"]:
        raise HTTPException(400, "Superadmin no puede abrir caja")
    
    sucursal_id = context["sucursal"]["id"]
    user_id = current_user["user"].id

    service = CashRegisterService(db)

    return service.get_current_session(user_id, sucursal_id)

@router.get("/current/journey-summary")
def get_journey_summary(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    context = current_user["context"]

    sucursal_id = context["sucursal"]["id"]
    user_id = current_user["user"].id

    service = CashRegisterService(db)

    return service.get_journey_summary(
        user_id=user_id,
        sucursal_id=sucursal_id
    )

@router.get("/current/expected-cash")
def get_expected_cash(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    context = current_user["context"]

    sucursal_id = context["sucursal"]["id"]
    user_id = current_user["user"].id

    service = CashRegisterService(db)

    return service.get_expected_cash(
        user_id=user_id,
        sucursal_id=sucursal_id
    )

@router.get("/history")
def get_cash_register_history(
    offset: int = 0,
    limit: int = 10,
    status: Optional[str] = None,
    branch_id: Optional[int] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    session: Session = Depends(get_db)
):
    service = CashRegisterService(session)
    data = service.get_history(
        session,
        offset,
        limit,
        status,
        branch_id,
        date_from,
        date_to
    )

    total = service.count_history(session)

    return {
        "data": data,
        "total": total
    }

@router.post("/close/{cash_register_id}")
def close_cash_register(
    cash_register_id: int,
    data: CashRegisterClose,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    context = current_user["context"]
    
    sucursal_id = context["sucursal"]["id"]
    user_id = current_user["user"].id
    
    service = CashRegisterService(db)

    return service.close_cash_register(
      cash_register_id, user_id, sucursal_id, data
    )

@router.post("/{cash_register_id}/movement")
def create_movement(
    cash_register_id: int,
    data: CashRegisterMovementCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    context = current_user["context"]
    
    sucursal_id = context["sucursal"]["id"]
    user_id = current_user["user"].id
    service = CashRegisterService(db)

    return service.add_movement(
      cash_register_id, user_id, sucursal_id, data
    )
    
@router.get("/{cash_register_id}/movements")
def get_movements(cash_register_id: int, db: Session = Depends(get_db)):
    service = CashRegisterService(db)
    return service.get_movements(cash_register_id)
    