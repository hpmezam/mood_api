from sqlmodel import Session
from datetime import datetime, timezone
from fastapi import HTTPException, status

from app.repositories.cash_register_repository import CashRegisterRepository
from app.repositories.user_sucursal_repository import UserSucursalRepository
from app.repositories.sale_repository import SaleRepository
from app.repositories.purchase_repository import PurchaseRepository
from app.repositories.cash_register_movement_repository import CashRegisterMovementRepository


from app.schemas.cash_register import (
    CashRegisterOpen, 
    CashRegisterClose,
    CashRegisterSalesSummary,
    CashRegisterMovementsSummary,
    CashRegisterJourneySummaryResponse,
    CashRegisterExpectedCashResponse,
    CashRegisterHistoryResponse
)
from app.models.cash_register import CashRegister, CashRegisterStatus, CashRegisterMovementType
from app.models.cash_register_movement import CashRegisterMovement
from app.utils.payment import PaymentMethod
class CashRegisterService:

    def __init__(self, db: Session):
        self.db = db
        self.cash_repo = CashRegisterRepository(db)
        self.us_repo = UserSucursalRepository(db)
        self.sale_repo = SaleRepository(db)
        self.purchase_repo = PurchaseRepository(db)
        self.movement_repo = CashRegisterMovementRepository(db)

    def calculate_expected_cash(self, cash: CashRegister):

        sales_cash = self.sale_repo.sum_by_cash_register_and_payment_method(
            cash.id,
            PaymentMethod.EFECTIVO
        )

        purchases = self.purchase_repo.sum_by_cash_register(cash.id)

        income = self.movement_repo.sum_by_type(
            cash.id,
            CashRegisterMovementType.INCOME
        )

        expense = self.movement_repo.sum_by_type(
            cash.id,
            CashRegisterMovementType.EXPENSE
        )

        withdrawal = self.movement_repo.sum_by_type(
            cash.id,
            CashRegisterMovementType.WITHDRAWAL
        )

        return (
            cash.opening_cash +
            sales_cash +
            income -
            expense -
            withdrawal -
            purchases
        )
           
    def open_cash_register(self, user_id: int, sucursal_id: int, data: CashRegisterOpen):
        user_sucursal = self.us_repo.get_by_user_and_sucursal(user_id, sucursal_id)
        if not user_sucursal:
            raise Exception("Usuario no pertenece a la sucursal")
        
        existing = self.cash_repo.get_open_by_user_sucursal(user_sucursal.id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya existe una caja abierta en esta sucursal con su usuario"
            )

        cash_register = CashRegister(
            register_code=f"CR-{sucursal_id}-{int(datetime.utcnow().timestamp())}",
            sucursal_id=sucursal_id,
            user_sucursal_id=user_sucursal.id, #type: ignore

            opening_cash=data.opening_cash,
            opening_cash_source=data.opening_cash_source,

            expected_cash=data.opening_cash,
            total_expected=data.opening_cash,

            status=CashRegisterStatus.OPEN,
            opening_notes=data.opening_notes,
            created_at=datetime.now(timezone.utc),
        )

        return self.cash_repo.create(cash_register)
    
    def get_current(self, sucursal_id: int):
    
        cash = self.cash_repo.get_open_by_sucursal(sucursal_id)
    
        if not cash:
            return {"active": False}
    
        sales_total = self.sale_repo.sum_by_cash_register(cash.id)
        purchase_total = self.purchase_repo.sum_by_cash_register(cash.id)
        movements_total = self.movement_repo.sum_by_cash_register(cash.id)
    
        expected_cash = self.calculate_expected_cash(cash)
    
        return {
            "cash_register": cash,
            "sales_total": sales_total,
            "purchase_total": purchase_total,
            "movements_total": movements_total,
            "expected_cash": expected_cash 
        }
        
    def get_current_session(self, user_id: int, sucursal_id: int):

        user_sucursal = self.us_repo.get_by_user_and_sucursal(user_id, sucursal_id)

        if not user_sucursal:
            raise HTTPException(status_code=404, detail="Usuario no pertenece a la sucursal")

        cash = self.cash_repo.get_open_by_user_sucursal(user_sucursal.id)

        if not cash:
            raise HTTPException(status_code=404, detail="No hay caja abierta")

        return {
            "id": cash.id,
            "register_code": cash.register_code,
            "opened_at": cash.opened_at,
            "opening_cash": cash.opening_cash,

            "sucursal": {
                "id": cash.sucursal.id,
                "name": cash.sucursal.name
            } if cash.sucursal else None,

            "cashier": {
                "user_sucursal_id": cash.user_sucursal.id,
                "first_name": cash.user_sucursal.user.person.first_name,
                "last_name": cash.user_sucursal.user.person.last_name
            } if cash.user_sucursal else None
        }
                     

    def add_movement(self, cash_register_id: int, user_id: int, sucursal_id: int, data):

        user_sucursal = self.us_repo.get_by_user_and_sucursal(user_id, sucursal_id)

        if not user_sucursal:
            raise HTTPException(status_code=403, detail="Usuario no pertenece a la sucursal")

        cash = self.cash_repo.get_by_id(cash_register_id)

        if not cash:
            raise HTTPException(status_code=404, detail="Caja no encontrada")

        if cash.user_sucursal_id != user_sucursal.id:
            raise HTTPException(status_code=403, detail="No puede modificar esta caja")

        if cash.status != CashRegisterStatus.OPEN:
            raise HTTPException(status_code=409, detail="Caja cerrada")

        # =========================================================
        # 1. Obtener último balance
        # =========================================================
        last_balance = self.movement_repo.get_last_balance(cash_register_id)

        if last_balance is None:
            last_balance = cash.opening_cash

        # =========================================================
        # 2. Definir signo del movimiento
        # =========================================================
        amount = data.amount

        if data.movement_type in [
            CashRegisterMovementType.EXPENSE,
            CashRegisterMovementType.WITHDRAWAL
        ]:
            signed_amount = -amount
        else:
            signed_amount = amount

        # =========================================================
        # 3. Calcular balance_after
        # =========================================================
        new_balance = last_balance + signed_amount

        # =========================================================
        # 4. Crear movimiento
        # =========================================================
        movement = CashRegisterMovement(
            cash_register_id=cash_register_id,
            movement_type=data.movement_type,
            amount=data.amount,
            balance_after=new_balance,
            description=data.description,
            reference_number=data.reference_number,
            created_by=user_sucursal.id
        )

        self.movement_repo.create(movement)

        return movement
    
    def close_cash_register(self, cash_register_id: int, user_id: int, sucursal_id: int, data):

        user_sucursal = self.us_repo.get_by_user_and_sucursal(user_id, sucursal_id)

        if not user_sucursal:
            raise Exception("Usuario no pertenece a la sucursal")

        cash = self.cash_repo.get_by_id(cash_register_id)

        if cash.status != CashRegisterStatus.OPEN:
            raise HTTPException(status_code=409, detail="La caja ya está cerrada")

        expected = self.calculate_expected_cash(cash)

        cash.expected_cash = expected
        cash.actual_cash = data.actual_cash
        cash.difference = data.actual_cash - expected

        cash.status = CashRegisterStatus.CLOSED
        cash.closed_at = datetime.now(timezone.utc)
        cash.closed_by = user_sucursal.id

        cash.cash_left_for_next_session = data.cash_left_for_next_session
        cash.cash_removed = data.cash_removed

        return self.cash_repo.update(cash)
    
    def get_journey_summary(self, user_id: int, sucursal_id: int):

        user_sucursal = self.us_repo.get_by_user_and_sucursal(user_id, sucursal_id)

        if not user_sucursal:
            raise Exception("Usuario no pertenece a la sucursal")

        cash = self.cash_repo.get_open_by_user_sucursal(user_sucursal.id)

        if not cash:
            raise HTTPException(status_code=404, detail="No existe caja abierta")

        sales_cash = self.sale_repo.sum_by_cash_register_and_payment_method(
            cash.id,
            PaymentMethod.EFECTIVO
        )

        sales_transfer = self.sale_repo.sum_by_cash_register_and_payment_method(
            cash.id,
            PaymentMethod.TRANSFERENCIA
        )

        income = self.movement_repo.sum_by_type(cash.id, CashRegisterMovementType.INCOME)
        expense = self.movement_repo.sum_by_type(cash.id, CashRegisterMovementType.EXPENSE)
        withdrawal = self.movement_repo.sum_by_type(cash.id, CashRegisterMovementType.WITHDRAWAL)

        return {
            "sales": {
                "cash": sales_cash,
                "transfer": sales_transfer,
                "total": sales_cash + sales_transfer
            },
            "movements": {
                "income": income,
                "expense": expense,
                "withdrawal": withdrawal,
                "total": income - expense - withdrawal
            }
        }
        
    def get_expected_cash(self, user_id: int, sucursal_id: int):

        user_sucursal = self.us_repo.get_by_user_and_sucursal(user_id, sucursal_id)

        if not user_sucursal:
            raise Exception("Usuario no pertenece a la sucursal")

        cash = self.cash_repo.get_open_by_user_sucursal(user_sucursal.id)

        if not cash:
            raise HTTPException(status_code=404, detail="No existe caja abierta")

        expected_cash = self.calculate_expected_cash(cash)

        return {
            "opening_cash": cash.opening_cash,
            "expected_cash": expected_cash
        }
        
    def get_movements(self, cash_register_id: int):

        movements = self.movement_repo.get_by_cash_register(cash_register_id)

        movement_list = [
            {
                "id": m.id,
                "date": m.created_at,
                "type": m.movement_type,
                "amount": m.amount,
                "description": m.description,
                "reference_number": m.reference_number,
                "balance_after": m.balance_after
            }
            for m in movements
        ]

        return {
            "total_movements": len(movements),
            "movements": movement_list
        }
        
    def get_history(
        self,
        session: Session,
        offset: int,
        limit: int,
        status=None,
        branch_id=None,
        date_from=None,
        date_to=None
    ):
        rows = self.cash_repo.get_history(
            session,
            offset=offset,
            limit=limit,
            status=status,
            branch_id=branch_id,
            date_from=date_from,
            date_to=date_to
        )

        result = []

        for r in rows:
            result.append(
                CashRegisterHistoryResponse(
                    id=r.id,
                    code=r.register_code,
                    cashier=r.user_sucursal.user.username if r.user_sucursal else "N/A",
                    opened_at=r.opened_at,
                    closed_at=r.closed_at,
                    opening_amount=r.opening_cash,
                    expected_cash=r.expected_cash,
                    counted_cash=r.actual_cash,
                    difference=r.difference,
                    status=r.status
                )
            )

        return result

    def count_history(self, session: Session):
        return len(self.cash_repo.count_history(session))