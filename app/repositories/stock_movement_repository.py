from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlmodel import Session, select
from sqlalchemy import select as sa_select, func, case, or_

from app.models.stock_movement import StockMovement
from app.models.product import Product
from app.models.sucursal import Sucursal
from app.models.user import User
from app.models.user_sucursal import UserSucursal
from app.models.inventory_bucket import InventoryBucket
from app.utils.movement import MovementType


class StockMovementRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, movement: StockMovement) -> StockMovement:
        self.db.add(movement)
        self.db.commit()
        self.db.refresh(movement)
        return movement

    def get(self, stock_movement_id: int) -> Optional[StockMovement]:
        return self.db.get(StockMovement, stock_movement_id)

    def list_all(self) -> list[StockMovement]:
        return list(self.db.exec(select(StockMovement)).all())

    def list_by_sucursal(self, sucursal_id: int) -> list[StockMovement]:
        return list(
            self.db.exec(
                select(StockMovement).where(StockMovement.sucursal_id == sucursal_id)
            ).all()
        )

    def get_grouped_movements(
        self, 
        sucursal_id: int, 
        product_id: int,
        inventory_bucket_id: int,
    ):
        """
        Retorna movimientos agrupados por tipo, pero solo para un bucket específico.
        """
        stmt = (
            select(
                StockMovement.movement_type,
                func.sum(StockMovement.quantity_base).label("total_quantity"),
            )
            .where(
                StockMovement.sucursal_id == sucursal_id,
                StockMovement.product_id == product_id,
                or_(
                    StockMovement.source_bucket_id == inventory_bucket_id,      # type: ignore
                    StockMovement.target_bucket_id == inventory_bucket_id,      # type: ignore
                ) 
            )
            .group_by(StockMovement.movement_type)
        )
        return self.db.exec(stmt).all()

    def sum_quantity_before_date(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
        before_date: datetime,
    ) -> Decimal:
        inc = or_(
            StockMovement.movement_type == MovementType.PRODUCTION_IN,       # type: ignore
            StockMovement.movement_type == MovementType.PURCHASE,            # type: ignore
            StockMovement.movement_type == MovementType.INITIAL_STOCK,       # type: ignore
        )

        dec = or_(
            StockMovement.movement_type == MovementType.SALE,                    # type: ignore
            StockMovement.movement_type == MovementType.PRODUCTION_OUT,          # type: ignore
            StockMovement.movement_type == MovementType.GIFT,                    # type: ignore
            StockMovement.movement_type == MovementType.WASTE,                   # type: ignore
            StockMovement.movement_type == MovementType.INTERNAL_CONSUMPTION,    # type: ignore
        )

        stmt = sa_select(
            func.coalesce(
                func.sum(
                    case(
                        (
                            inc & (StockMovement.target_bucket_id == inventory_bucket_id),
                            StockMovement.quantity_base,
                        ),
                        (
                            dec & (StockMovement.source_bucket_id == inventory_bucket_id),
                            -StockMovement.quantity_base,
                        ),
                        (
                            (StockMovement.movement_type == MovementType.ADJUSTMENT)  # type: ignore
                            & (StockMovement.target_bucket_id == inventory_bucket_id),
                            StockMovement.quantity_base,
                        ),
                        (
                            (StockMovement.movement_type == MovementType.ADJUSTMENT)  # type: ignore
                            & (StockMovement.source_bucket_id == inventory_bucket_id),
                            StockMovement.quantity_base,
                        ),
                        else_=0,
                    )
                ),
                0,
            )
        ).where(
            StockMovement.sucursal_id == sucursal_id,   # type: ignore
            StockMovement.product_id == product_id,     # type: ignore
            StockMovement.created_at < before_date,     # type: ignore
        )

        value = self.db.exec(stmt).one()  # type: ignore
        return value if isinstance(value, Decimal) else Decimal(str(value))

    def get_movements_by_date(
        self, 
        sucursal_id: int, 
        product_id: int, 
        start_date: datetime, 
        end_date: datetime,
        inventory_bucket_id: Optional[int] = None,
    ) -> list[StockMovement]:
        stmt = select(StockMovement).where(
            StockMovement.sucursal_id == sucursal_id,
            StockMovement.product_id == product_id,
            StockMovement.created_at >= start_date,
            StockMovement.created_at <= end_date,
        )
        
        if inventory_bucket_id is not None:
            stmt = stmt.where(
                or_(
                    StockMovement.source_bucket_id == inventory_bucket_id,  # type: ignore
                    StockMovement.target_bucket_id == inventory_bucket_id,  # type: ignore
                )
            ) 

        return list(self.db.exec(stmt).all())

    def get_current_stock_all_items(self, sucursal_id: int):
        """
        Retorna stock agrupado por producto y bucket.
        """
        inc = or_(
            StockMovement.movement_type == MovementType.PRODUCTION_IN,       # type: ignore
            StockMovement.movement_type == MovementType.PURCHASE,            # type: ignore
            StockMovement.movement_type == MovementType.INITIAL_STOCK,       # type: ignore
        )

        dec = or_(
            StockMovement.movement_type == MovementType.SALE,                    # type: ignore
            StockMovement.movement_type == MovementType.PRODUCTION_OUT,          # type: ignore
            StockMovement.movement_type == MovementType.GIFT,                    # type: ignore
            StockMovement.movement_type == MovementType.WASTE,                   # type: ignore
            StockMovement.movement_type == MovementType.INTERNAL_CONSUMPTION,    # type: ignore
        )

        stmt = sa_select(
            StockMovement.product_id,        # type: ignore
            StockMovement.target_bucket_id,  # type: ignore
            func.coalesce(
                func.sum(
                    case(
                        (
                            inc & StockMovement.target_bucket_id.isnot(None), # type: ignore
                            StockMovement.quantity_base,
                        ),
                        (
                            dec & StockMovement.source_bucket_id.isnot(None), # type: ignore
                            -StockMovement.quantity_base,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("current_stock"),        # type: ignore
        ).where(
            StockMovement.sucursal_id == sucursal_id
        ).group_by(
            StockMovement.product_id,
            StockMovement.target_bucket_id,
        )

        return self.db.exec(stmt).all()

    def get_movement_history(
        self, 
        sucursal_id: int, 
        product_id: int,
        inventory_bucket_id: Optional[int] = None,
    ) -> list[StockMovement]:
        stmt = (
            select(StockMovement)
            .where(
                StockMovement.sucursal_id == sucursal_id,
                StockMovement.product_id == product_id
            )
            .order_by(StockMovement.created_at.desc())  # type: ignore
        )
        
        if inventory_bucket_id is not None:
            stmt = stmt.where(
                or_(
                    StockMovement.source_bucket_id == inventory_bucket_id,  # type: ignore
                    StockMovement.target_bucket_id == inventory_bucket_id,  # type: ignore
                )
            )

        return list(self.db.exec(stmt).all())

    def exists_reference(self, reference_type: str, reference_id: int) -> bool:
        stmt = select(StockMovement.id).where(
            StockMovement.reference_type == reference_type,
            StockMovement.reference_id == reference_id,
        )
        return self.db.exec(stmt).first() is not None
    
    def get_current_stock_all_products(self, sucursal_id: int):
        """
        Retorna el stock actual de todos los productos en una sucursal, agrupado por bucket.

        Calcula el stock como:
        entradas - salidas + ajustes
        """
        inc = or_(
            StockMovement.movement_type == MovementType.PURCHASE,            # type: ignore
            StockMovement.movement_type == MovementType.PRODUCTION_IN,       # type: ignore
            StockMovement.movement_type == MovementType.INITIAL_STOCK,       # type: ignore
        )

        dec = or_(
            StockMovement.movement_type == MovementType.SALE,                    # type: ignore
            StockMovement.movement_type == MovementType.PRODUCTION_OUT,          # type: ignore
            StockMovement.movement_type == MovementType.GIFT,                    # type: ignore
            StockMovement.movement_type == MovementType.WASTE,                   # type: ignore
            StockMovement.movement_type == MovementType.INTERNAL_CONSUMPTION,    # type: ignore
        )

        bucket_expr = func.coalesce(
            StockMovement.target_bucket_id,
            StockMovement.source_bucket_id,
        )

        stmt = (
            sa_select(
                StockMovement.product_id,               # type: ignore
                Product.name,                           # type: ignore
                bucket_expr.label("inventory_bucket_id"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                inc & StockMovement.target_bucket_id.isnot(None),   # type: ignore
                                StockMovement.quantity_base,
                            ),
                            (
                                dec & StockMovement.source_bucket_id.isnot(None),   # type: ignore
                                -StockMovement.quantity_base,
                            ),
                            (
                                (StockMovement.movement_type == MovementType.ADJUSTMENT)    # type: ignore
                                & StockMovement.target_bucket_id.isnot(None),               # type: ignore
                                StockMovement.quantity_base,
                            ),
                            (
                                (StockMovement.movement_type == MovementType.ADJUSTMENT)  # type: ignore
                                & StockMovement.source_bucket_id.isnot(None),             # type: ignore
                                StockMovement.quantity_base,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ).label("current_stock"),
            )
            .join(Product, Product.id == StockMovement.product_id)
            .where(StockMovement.sucursal_id == sucursal_id)
            .group_by(
                StockMovement.product_id,
                Product.name,
                bucket_expr,
            )
        )

        return self.db.exec(stmt).all()
    
    def list_table(
        self,
        sucursal_id: Optional[int] = None,
        search: Optional[str] = None,
        movement_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        skip: int = 0,
        limit: int = 50,
    ):
        source_bucket = InventoryBucket.__table__.alias("source_bucket")        # type: ignore
        target_bucket = InventoryBucket.__table__.alias("target_bucket")        # type: ignore

        stmt = (
            sa_select(
                StockMovement.id.label("id"),                                   # type: ignore
                StockMovement.created_at.label("created_at"),                   # type: ignore
                StockMovement.sucursal_id.label("sucursal_id"),                 # type: ignore
                Sucursal.name.label("sucursal_name"),                           # type: ignore
                StockMovement.product_id.label("product_id"),                   # type: ignore
                Product.name.label("product_name"),                             # type: ignore
                Product.base_unit.label("base_unit"),                           # type: ignore
                StockMovement.movement_type.label("movement_type"),             # type: ignore
                StockMovement.quantity_base.label("quantity_base"),             # type: ignore

                StockMovement.source_bucket_id.label("source_bucket_id"),       # type: ignore
                source_bucket.c.name.label("source_bucket_name"),
                source_bucket.c.code.label("source_bucket_code"),

                StockMovement.target_bucket_id.label("target_bucket_id"),       # type: ignore
                target_bucket.c.name.label("target_bucket_name"),
                target_bucket.c.code.label("target_bucket_code"),

                StockMovement.reference_type.label("reference_type"),           # type: ignore
                StockMovement.reference_id.label("reference_id"),               # type: ignore
                User.username.label("username"),                                # type: ignore
                StockMovement.user_sucursal_id.label("user_sucursal_id"),       # type: ignore
            )
            .select_from(StockMovement)
            .join(Product, Product.id == StockMovement.product_id)                                  # type: ignore
            .join(Sucursal, Sucursal.id == StockMovement.sucursal_id)                               # type: ignore
            .outerjoin(UserSucursal, UserSucursal.id == StockMovement.user_sucursal_id)             # type: ignore
            .outerjoin(User, User.id == UserSucursal.user_id)                                       # type: ignore
            .outerjoin(source_bucket, source_bucket.c.id == StockMovement.source_bucket_id)
            .outerjoin(target_bucket, target_bucket.c.id == StockMovement.target_bucket_id)
        )

        count_stmt = (
            sa_select(func.count())
            .select_from(StockMovement)
            .join(Product, Product.id == StockMovement.product_id)              # type: ignore
            .join(Sucursal, Sucursal.id == StockMovement.sucursal_id)           # type: ignore
        )

        if sucursal_id is not None:
            stmt = stmt.where(StockMovement.sucursal_id == sucursal_id)                 # type: ignore
            count_stmt = count_stmt.where(StockMovement.sucursal_id == sucursal_id)     # type: ignore

        if search:
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    Product.name.ilike(pattern),               # type: ignore
                    source_bucket.c.name.ilike(pattern),
                    target_bucket.c.name.ilike(pattern),
                    source_bucket.c.code.ilike(pattern),
                    target_bucket.c.code.ilike(pattern),
                )
            )
            count_stmt = count_stmt.where(Product.name.ilike(pattern))  # type: ignore

        if movement_type:
            stmt = stmt.where(StockMovement.movement_type == movement_type)                 # type: ignore
            count_stmt = count_stmt.where(StockMovement.movement_type == movement_type)     # type: ignore

        if start_date:
            stmt = stmt.where(StockMovement.created_at >= start_date)                       # type: ignore
            count_stmt = count_stmt.where(StockMovement.created_at >= start_date)           # type: ignore

        if end_date:
            stmt = stmt.where(StockMovement.created_at <= end_date)                         # type: ignore
            count_stmt = count_stmt.where(StockMovement.created_at <= end_date)             # type: ignore

        stmt = stmt.order_by(StockMovement.created_at.desc()).offset(skip).limit(limit)     # type: ignore

        rows = self.db.exec(stmt).all()             # type: ignore
        total = self.db.exec(count_stmt).one()[0]   # type: ignore

        return rows, total