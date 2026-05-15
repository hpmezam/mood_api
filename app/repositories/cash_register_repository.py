from app.models.user_sucursal import UserSucursal
from sqlmodel import Session, select
from app.models.cash_register import CashRegister, CashRegisterStatus
from typing import Optional
from datetime import date

class CashRegisterRepository:
    def __init__(self, db: Session):
        self.db = db
        
    def get_open_by_sucursal(self, user_sucursal_id: int) -> Optional[CashRegister]:
        statement = select(CashRegister).where(
            CashRegister.user_sucursal_id == user_sucursal_id,
            CashRegister.status == CashRegisterStatus.OPEN
        )
        return self.db.exec(statement).first()
    
    def get_open_by_user_sucursal(
        self,
        user_sucursal_id: int
    ) -> Optional[CashRegister]:

        statement = select(CashRegister).where(
            CashRegister.user_sucursal_id == user_sucursal_id,
            CashRegister.status == CashRegisterStatus.OPEN
        )

        return self.db.exec(statement).first()
    
    def create(self, cash_register: CashRegister) -> CashRegister:
        self.db.add(cash_register)
        self.db.commit()
        self.db.refresh(cash_register)
        return cash_register        
    
    def get_by_id(self, id: int) -> Optional[CashRegister]:
        return self.db.get(CashRegister, id)

    # Verificar si ya existe cierre para esa sucursal hoy
    def get_by_sucursal_and_date(self, sucursal_id: int, date) -> Optional[CashRegister]:
        return self.db.exec(
            select(CashRegister)
            .join(CashRegister.user_sucursal)
            .where(
                CashRegister.user_sucursal.has(sucursal_id=sucursal_id),
                CashRegister.date >= date,
            )
        ).first()

    # Historial por sucursal
    def list_by_sucursal(self, sucursal_id: int) -> list[CashRegister]:
        return list(
            self.db.exec(
                select(CashRegister)
                .join(UserSucursal, CashRegister.user_sucursal_id == UserSucursal.id)
                .where(UserSucursal.sucursal_id == sucursal_id)
            ).all()
        )

    def cancel(self, cash_register: CashRegister) -> CashRegister:
        cash_register.status = CashRegisterStatus.CANCELLED
        self.db.commit()
        self.db.refresh(cash_register)
        return cash_register

    def update(self, cash_register: CashRegister) -> CashRegister:
        self.db.add(cash_register)
        self.db.commit()
        self.db.refresh(cash_register)
        return cash_register
    
    def get_history(
        self,
        session: Session,
        offset: int = 0,
        limit: int = 10,
        status: str | None = None,
        branch_id: int | None = None,
        date_from=None,
        date_to=None
    ):
        query = select(CashRegister)

        if status:
            query = query.where(CashRegister.status == status)

        if branch_id:
            query = query.where(CashRegister.sucursal_id == branch_id)

        if date_from:
            query = query.where(CashRegister.opened_at >= date_from)

        if date_to:
            query = query.where(CashRegister.opened_at <= date_to)

        query = query.order_by(CashRegister.opened_at.desc())

        return session.exec(query.offset(offset).limit(limit)).all()


    def count_history(self, session: Session):
        return session.exec(select(CashRegister)).all()