from datetime import datetime, time, date as dt_date
from typing import Optional

from sqlalchemy.orm import selectinload
from sqlmodel import Session, select

from app.models.purchase import Purchase
from app.models.purchase_item import PurchaseItem
from app.models.supplier import Supplier
from app.models.product_presentation import ProductPresentation
from app.models.user_sucursal import UserSucursal
from sqlalchemy import desc
from sqlalchemy import func

class PurchaseRepository:
    """
    Repositorio para manejar operaciones CRUD sobre Compras.
    Interactúa directamente con la base de datos.
    """
    
    def __init__(self, db: Session):
        self.db = db
        
    def add(self, purchase: Purchase) -> Purchase:
        self.db.add(purchase)
        return purchase

    # ======================================================
    # LISTADO (LIVIANO) - NO items
    # ======================================================
    def list_all(self) -> list[Purchase]:
        stmt = (
            select(Purchase)
            .options(
                selectinload(Purchase.purchase_items)                            # type: ignore
                .selectinload(PurchaseItem.product_presentation)                 # type: ignore
                .selectinload(ProductPresentation.product),                      # type: ignore
                selectinload(Purchase.created_by_user_sucursal).selectinload(UserSucursal.user),                 # type: ignore
                selectinload(Purchase.sucursal),                                 # type: ignore
                selectinload(Purchase.supplier).selectinload(Supplier.company),  # type: ignore
                selectinload(Purchase.supplier).selectinload(Supplier.person),   # type: ignore
            )
            .order_by(desc(Purchase.purchase_date))     # type: ignore
        )
        return list(self.db.exec(stmt).all())

    def list_compact(self, sucursal_id: int | None = None) -> list[tuple[Purchase, int]]:
        stmt = (
            select(Purchase, func.count(PurchaseItem.id).label("items_count")) # type: ignore
            .join(PurchaseItem, PurchaseItem.purchase_id == Purchase.id, isouter=True) # type: ignore
            .options(
                selectinload(Purchase.supplier).selectinload(Supplier.company),  # type: ignore
                selectinload(Purchase.supplier).selectinload(Supplier.person),   # type: ignore
                selectinload(Purchase.sucursal),                                 # type: ignore
                selectinload(Purchase.created_by_user_sucursal).selectinload(UserSucursal.user),                             # type: ignore
            )
            .group_by(Purchase.id) # type: ignore
            .order_by(desc(Purchase.purchase_date)) # type: ignore
        )

        if sucursal_id is not None:
            stmt = stmt.where(Purchase.sucursal_id == sucursal_id)

        return list(self.db.exec(stmt).all())  
     
    def list_by_date(
        self,
        day: dt_date,
        sucursal_id: int | None = None
    ) -> list[Purchase]:
        start = datetime.combine(day, time.min)
        end = datetime.combine(day, time.max)

        stmt = (
            select(Purchase)
            .options(
                selectinload(Purchase.supplier).selectinload(Supplier.company),  # type: ignore
                selectinload(Purchase.supplier).selectinload(Supplier.person),   # type: ignore
            )
            .where(
                Purchase.purchase_date >= start,
                Purchase.purchase_date <= end,
            )
            .order_by(desc(Purchase.purchase_date)) # type: ignore
        )

        if sucursal_id is not None:
            stmt = stmt.where(Purchase.sucursal_id == sucursal_id)

        return list(self.db.exec(stmt).all())
    
    # ======================================================
    # DETALLE (COMPLETO) - items + product
    # ======================================================
    def get(self, purchase_id: int) -> Optional[Purchase]:
        stmt = (
            select(Purchase)
            .options(
                selectinload(Purchase.supplier).selectinload(Supplier.company),             # type: ignore
                selectinload(Purchase.supplier).selectinload(Supplier.person),              # type: ignore
                selectinload(Purchase.sucursal),
                selectinload(Purchase.created_by_user_sucursal).selectinload(UserSucursal.user),
                selectinload(Purchase.purchase_items)
                .selectinload(PurchaseItem.product_presentation)
                .selectinload(ProductPresentation.product),
                selectinload(Purchase.purchase_items)
                .selectinload(PurchaseItem.supplier_product_presentation),
            )
            .where(Purchase.id == purchase_id)
        )
        return self.db.exec(stmt).first()
    

    
    # ----------------------------
    #   Crear una compra
    # ----------------------------    
    def create(self, purchase: Purchase) -> Purchase:
        self.db.add(purchase)
        self.db.commit()
        self.db.refresh(purchase)
        return purchase
    # ----------------------------
    #   Actualizar una compra
    # ----------------------------    
    def update(self, purchase: Purchase) -> Purchase:
        self.db.add(purchase)
        self.db.commit()
        self.db.refresh(purchase)
        return purchase
    
    def get_purchases_by_date(
        self,
        day: dt_date,
        sucursal_id: int | None = None
    ) -> list[Purchase]:
        start = datetime.combine(day, time.min)
        end = datetime.combine(day, time.max)

        stmt = (
            select(Purchase)
            .options(selectinload(Purchase.purchase_items))  # type: ignore
            .where(Purchase.purchase_date >= start, Purchase.purchase_date <= end)
        )

        if sucursal_id is not None:
            stmt = stmt.where(Purchase.sucursal_id == sucursal_id)

        return list(self.db.exec(stmt).all())
    
    def search(
        self,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        sucursal_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 10,
        status: Optional[str] = None
    ):
            date_from_dt = datetime.strptime(date_from, "%Y-%m-%d") if date_from else None
            date_to_dt = datetime.strptime(date_to, "%Y-%m-%d").replace(hour=23, minute=59, second=59) if date_to else None

            stmt = (
                select(Purchase, func.count(PurchaseItem.id).label("items_count"))
                .outerjoin(PurchaseItem, PurchaseItem.purchase_id == Purchase.id)  # ← outerjoin para incluir compras sin items
                .options(
                    selectinload(Purchase.supplier).selectinload(Supplier.company),
                    selectinload(Purchase.supplier).selectinload(Supplier.person),
                    selectinload(Purchase.sucursal),
                    selectinload(Purchase.created_by_user_sucursal).selectinload(UserSucursal.user),
                )
                .group_by(Purchase.id)  # ← necesario para el count
                .order_by(desc(Purchase.purchase_date))
            )

            print("date_from_dt:", date_from_dt)
            print("date_to_dt:", date_to_dt)
            print("sucursal_id:", sucursal_id)
            if date_from_dt:
                stmt = stmt.where(Purchase.purchase_date >= date_from_dt)
            if date_to_dt:
                stmt = stmt.where(Purchase.purchase_date <= date_to_dt)
            if sucursal_id is not None:
                stmt = stmt.where(Purchase.sucursal_id == sucursal_id)
            if status:
                stmt = stmt.where(Purchase.status == status)
            stmt = stmt.offset(skip).limit(limit)

            results = list(self.db.exec(stmt).all())
            print("total resultados:", len(results))

            return results

    def sum_by_cash_register(self, cash_register_id: int):
        return self.db.exec(
            select(func.coalesce(func.sum(Purchase.total_amount), 0))
            .where(Purchase.cash_register_id == cash_register_id)
        ).one()