# repositories/cash_register_movement_repository.py
from sqlalchemy import func
from sqlmodel import Session, select
from app.models.cash_register_movement import CashRegisterMovement

class CashRegisterMovementRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, movement: CashRegisterMovement) -> CashRegisterMovement:
        self.db.add(movement)
        self.db.commit()
        self.db.refresh(movement)
        return movement

    def list_by_cash_register(self, cash_register_id: int) -> list[CashRegisterMovement]:
        return list(
            self.db.exec(
                select(CashRegisterMovement)
                .where(CashRegisterMovement.cash_register_id == cash_register_id)
            ).all()
        )
        
    def sum_by_cash_register(self, cash_register_id: int):
        return self.db.exec(
            select(func.coalesce(func.sum(CashRegisterMovement.amount), 0))
            .where(CashRegisterMovement.cash_register_id == cash_register_id)
        ).one()
        
    def sum_by_type(
        self,
        cash_register_id: int,
        movement_type
    ):
    
        statement = select(
            func.coalesce(func.sum(CashRegisterMovement.amount), 0)
        ).where(
            CashRegisterMovement.cash_register_id == cash_register_id,
            CashRegisterMovement.movement_type == movement_type
        )
    
        return self.db.exec(statement).one()
    
    def get_by_cash_register(self, cash_register_id: int):
        statement = (
            select(CashRegisterMovement)
            .where(CashRegisterMovement.cash_register_id == cash_register_id)
            .order_by(CashRegisterMovement.created_at.asc())
        )
        return self.db.exec(statement).all()
    
    def get_last_balance(self, cash_register_id: int):
        stmt = (
            select(CashRegisterMovement)
            .where(CashRegisterMovement.cash_register_id == cash_register_id)
            .order_by(CashRegisterMovement.id.desc())
            .limit(1)
        )

        result = self.db.exec(stmt).first()

        if not result:
            return None

        return result.balance_after