from sqlalchemy import func
from app.models.sale_item import SaleItem
from sqlmodel import Session, select
from sqlalchemy.orm import selectinload
from app.schemas.sale import SaleCreate, SaleUpdate, SaleSearch
from app.models.sale import Sale
from app.models.product_presentation import ProductPresentation
from typing import Optional
from app.models.user_sucursal import UserSucursal
from datetime import date,datetime, time
from app.utils.payment import PaymentMethod
class SaleRepository:
    """
    Repositorio para manejar operaciones CRUD sobre Sale.
    Interactúa directamente con la base de datos.
    """
    
    def __init__(self, db:Session):
        self.db = db
        
    def create(self, sale: Sale) -> Sale:
        self.db.add(sale)
        self.db.commit()
        self.db.refresh(sale)
        return sale
        
    #Obtiene una venta con sus items
    def get(self, sale_id: int) -> Optional[Sale]:
        return self.db.exec(
            select(Sale)
            .options(
                selectinload(Sale.sale_items)
                .selectinload(SaleItem.product_presentation)
                .selectinload(ProductPresentation.product)
            )
            .where(Sale.id == sale_id)
        ).first()
        
    #Obtiene todas las ventas con sus items
    def get_all(
        self,
        sucursal_id: Optional[int] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ):
        print("sucursal_id", sucursal_id)
        print("date_from", date_from)
        print("date_to", date_to)
        print("skip", skip)
        print("limit", limit)
        date_from_dt = datetime.strptime(date_from, "%Y-%m-%d") if date_from else None
        date_to_dt = datetime.strptime(date_to, "%Y-%m-%d").replace(hour=23, minute=59, second=59) if date_to else None
        statement = (
        select(
            Sale.id,
            Sale.sale_date,
            Sale.total_amount,
            Sale.payment_method,
            func.count(SaleItem.id).label("items_count")
        )
        .join(SaleItem, SaleItem.sale_id == Sale.id)
        .group_by(Sale.id)
        .offset(skip)
        .limit(limit)
        )
        if sucursal_id is not None:
            statement = statement.where(Sale.user_sucursal_id == sucursal_id)
        if date_from_dt is not None:
            statement = statement.where(Sale.sale_date >= date_from_dt)
        if date_to_dt is not None:
            statement = statement.where(Sale.sale_date <= date_to_dt)
        return self.db.exec(statement).all()
    #Actualiza una venta
    def update(self, sale: Sale) -> Sale:
        self.db.add(sale)
        self.db.commit()
        self.db.refresh(sale)
        return sale
    #Elimina una venta (los items se eliminan en cascada)
    def delete(self, sale: Sale) -> None:
        self.db.delete(sale)
        self.db.commit()
    #Elimina todos los items de una venta
    def delete_sale_items(self, sale: Sale) -> None:
        for item in sale.sale_items:
            self.db.delete(item)
        self.db.commit()
    #Obtiene las ventas por fecha
    def get_sales_by_date(
        self,
        date: datetime.date,
        sucursal_id: int | None = None
    ) -> list[Sale]:

        start = datetime.combine(date, time.min)  # 00:00:00
        end = datetime.combine(date, time.max)    # 23:59:59.999999

        statement = (
            select(Sale)
            .options(
                selectinload(Sale.sale_items)
            )
            .where(Sale.sale_date >= start)
            .where(Sale.sale_date <= end)
        )

        if sucursal_id is not None:
            statement = statement.where(Sale.user_sucursal_id == sucursal_id)

        sales = self.db.exec(statement).all()

        print(f"Ventas encontradas para la fecha {date}: {len(sales)}")
        return sales
    #Obtiene las ventas por rango de fechas
    def get_sales_by_date_range(
        self,
        start_date: date,
        end_date: date,
        sucursal_id: Optional[int] = None
    ) -> list[Sale]:

            start = datetime.combine(start_date, time.min)
            end = datetime.combine(end_date, time.max)

            statement = (
                select(Sale)
                .options(selectinload(Sale.sale_items))
                .where(Sale.sale_date >= start)
                .where(Sale.sale_date <= end)
            )

            if sucursal_id is not None:
                statement = (
                    statement
                    .join(UserSucursal, Sale.user_sucursal_id == UserSucursal.id)
                    .where(UserSucursal.sucursal_id == sucursal_id)  # ← correcto
                )

            sales = self.db.exec(statement).all()
            print(f"Ventas encontradas: {sales}")
            return sales
        
    def sum_by_cash_register(self, cash_register_id: int):
        return self.db.exec(
            select(func.coalesce(func.sum(Sale.total_amount), 0))
            .where(Sale.cash_register_id == cash_register_id)
        ).one()
        
    def sum_by_cash_register_and_payment_method(
        self,
        cash_register_id: int,
        payment_method: PaymentMethod
    ):
        statement = select(
            func.coalesce(func.sum(Sale.total_amount), 0)
        ).where(
            Sale.cash_register_id == cash_register_id,
            Sale.payment_method == payment_method
        )

        return self.db.exec(statement).one()