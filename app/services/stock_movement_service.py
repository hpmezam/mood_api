from typing import List, Optional
from datetime import datetime, timezone
from decimal import Decimal

from sqlmodel import Session

from app.models.stock_movement import StockMovement
from app.models.product_stock import ProductStock
from app.schemas.stock_movement import (
    StockMovementCreate,
    StockMovementListResponse,
    StockMovementTableRow
)
from app.utils.movement import MovementType, ReferenceType
from app.repositories.stock_movement_repository import StockMovementRepository
from app.repositories.sucursal_repository import SucursalRepository
from app.repositories.user_sucursal_repository import UserSucursalRepository
from app.repositories.product_stock_repository import ProductStockRepository


class StockMovementService:
    """
    Servicio de negocio para movimientos de stock.

    Centraliza:
    - registro de eventos de stock
    - validaciones de sucursal y usuario
    - cálculo de stock actual
    - consultas históricas
    """

    def __init__(self, db: Session):
        self.db = db
        self.stock_repo = StockMovementRepository(db)
        self.s_repo = SucursalRepository(db)
        self.us_repo = UserSucursalRepository(db)
        self.ps_repo = ProductStockRepository(db)
        
        
    def _get_direction(self, movement_type: MovementType) -> str:
        if movement_type in [
            MovementType.PURCHASE,
            MovementType.PRODUCTION_IN,
            MovementType.INITIAL_STOCK,
        ]:
            return "IN"

        if movement_type in [
            MovementType.SALE,
            MovementType.PRODUCTION_OUT,
            MovementType.WASTE,
            MovementType.GIFT,
            MovementType.INTERNAL_CONSUMPTION,
        ]:
            return "OUT"

        return "ADJUSTMENT"


    def _build_reference_label(
        self,
        reference_type: Optional[ReferenceType],
        reference_id: Optional[int],
    ) -> Optional[str]:
        if not reference_type:
            return None

        labels = {
            ReferenceType.PURCHASE: "Compra",
            ReferenceType.SALE: "Venta",
            ReferenceType.PRODUCTION: "Producción",
            ReferenceType.INITIAL_LOAD: "Carga inicial",
            ReferenceType.MANUAL: "Manual",
        }

        prefix = labels.get(reference_type, str(reference_type))

        if reference_id is None:
            return prefix

        return f"{prefix} #{reference_id}"

    def _resolve_bucket_for_stock_update(
        self,
        movement_type: MovementType,
        source_bucket_id: Optional[int],
        target_bucket_id: Optional[int],
    ) -> int:
        """
        Determina qué bucket afecta el stock según el tipo de movimiento.
        """
        if movement_type in [
            MovementType.INITIAL_STOCK,
            MovementType.PURCHASE,
            MovementType.PRODUCTION_IN,
        ]:
            if target_bucket_id is None:
                raise ValueError("Este movimiento requiere target_bucket_id")
            return target_bucket_id

        if movement_type in [
            MovementType.SALE,
            MovementType.PRODUCTION_OUT,
            MovementType.INTERNAL_CONSUMPTION,
            MovementType.WASTE,
            MovementType.GIFT,
        ]:
            if source_bucket_id is None:
                raise ValueError("Este movimiento requiere source_bucket_id")
            return source_bucket_id

        if movement_type == MovementType.ADJUSTMENT:
            # Para ajuste, permitimos cualquiera de los dos, priorizando target.
            bucket_id = target_bucket_id or source_bucket_id
            if bucket_id is None:
                raise ValueError("El ajuste requiere source_bucket_id o target_bucket_id")
            return bucket_id

        raise ValueError("No se pudo resolver el bucket del movimiento")
       
    def _update_to_product_stock(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
        movement_type: MovementType,
        quantity_base: Decimal,
        incoming_unit_base_cost: Optional[Decimal] = None,
    ):
        delta = Decimal("0")

        if movement_type in [
            MovementType.INITIAL_STOCK,
            MovementType.PURCHASE,
            MovementType.PRODUCTION_IN,
        ]:
            delta = quantity_base

        elif movement_type in [
            MovementType.SALE,
            MovementType.PRODUCTION_OUT,
            MovementType.INTERNAL_CONSUMPTION,
            MovementType.WASTE,
            MovementType.GIFT,
        ]:
            delta = -quantity_base

        elif movement_type == MovementType.ADJUSTMENT:
            delta = quantity_base

        product_stock = self.ps_repo.get_by_sucursal_product_and_bucket(
            sucursal_id=sucursal_id,
            product_id=product_id,
            inventory_bucket_id=inventory_bucket_id,
        )

        if not product_stock:
            if delta < 0:
                raise ValueError("No existe stock previo en ese bucket para aplicar una salida")

            avg_cost = incoming_unit_base_cost if incoming_unit_base_cost is not None else None

            product_stock = ProductStock(
                sucursal_id=sucursal_id,
                product_id=product_id,
                inventory_bucket_id=inventory_bucket_id,
                quantity_base=delta,  # type: ignore
                avg_cost=avg_cost,    # type: ignore
                updated_at=datetime.now(timezone.utc),
            )
        else:
            current_qty = Decimal(str(product_stock.quantity_base))
            new_quantity = current_qty + delta

            if new_quantity < 0:
                raise ValueError("El stock no puede quedar negativo en ese bucket")

            if (
                movement_type in [
                    MovementType.INITIAL_STOCK,
                    MovementType.PURCHASE,
                    MovementType.PRODUCTION_IN,
                ]
                and incoming_unit_base_cost is not None
                and delta > 0
            ):
                current_avg_cost = Decimal(str(product_stock.avg_cost or 0))

                if current_qty <= 0:
                    new_avg_cost = incoming_unit_base_cost
                else:
                    new_avg_cost = (
                        (current_qty * current_avg_cost)
                        + (delta * incoming_unit_base_cost)
                    ) / new_quantity

                product_stock.avg_cost = new_avg_cost

            product_stock.quantity_base = new_quantity
            product_stock.updated_at = datetime.now(timezone.utc)

        self.ps_repo.save(product_stock)
        
    def list_table(
        self,
        sucursal_id: Optional[int] = None,
        search: Optional[str] = None,
        movement_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> StockMovementListResponse:
        rows, total = self.stock_repo.list_table(
            sucursal_id=sucursal_id,
            search=search,
            movement_type=movement_type,
            start_date=start_date,
            end_date=end_date,
            skip=skip,
            limit=limit,
        )

        return StockMovementListResponse(
            items=[
                StockMovementTableRow(
                    id=row.id,
                    created_at=row.created_at,
                    product_id=row.product_id,
                    product_name=row.product_name,
                    base_unit=row.base_unit,
                    movement_type=row.movement_type,
                    direction=self._get_direction(row.movement_type),
                    quantity_base=row.quantity_base,
                    source_bucket_id=getattr(row, "source_bucket_id", None),
                    source_bucket_name=getattr(row, "source_bucket_name", None),
                    source_bucket_code=getattr(row, "source_bucket_code", None),
                    target_bucket_id=getattr(row, "target_bucket_id", None),
                    target_bucket_name=getattr(row, "target_bucket_name", None),
                    target_bucket_code=getattr(row, "target_bucket_code", None),
                    reference_type=row.reference_type,
                    reference_id=row.reference_id,
                    reference_label=self._build_reference_label(
                        row.reference_type,
                        row.reference_id,
                    ),
                    username=row.username,
                    sucursal_name=row.sucursal_name,
                )
                for row in rows
            ],
            total=total,
        )

    # ======================================================
    # MÉTODO BASE PRIVADO
    # ======================================================
    def _create_movement(
        self,
        data: StockMovementCreate,
        user_id: int,
        incoming_unit_base_cost: Optional[Decimal] = None,
    ) -> StockMovement:
        sucursal = self.s_repo.get(data.sucursal_id)
        if not sucursal:
            raise ValueError("Sucursal no encontrada")

        user_sucursal = self.us_repo.get_active(
            user_id=user_id,
            sucursal_id=data.sucursal_id
        )
        if not user_sucursal:
            raise ValueError("Usuario no autorizado para esta sucursal")

        if data.movement_type != MovementType.ADJUSTMENT and data.quantity_base <= 0:
            raise ValueError("La cantidad debe ser mayor a 0")

        if data.movement_type == MovementType.ADJUSTMENT and data.quantity_base == 0:
            raise ValueError("El ajuste no puede ser 0")

        bucket_id = self._resolve_bucket_for_stock_update(
            movement_type=data.movement_type,
            source_bucket_id=data.source_bucket_id,
            target_bucket_id=data.target_bucket_id,
        )

        movement = StockMovement(
            sucursal_id=data.sucursal_id,
            user_sucursal_id=user_sucursal.id,  # type: ignore
            product_id=data.product_id,
            
            source_bucket_id=data.source_bucket_id,
            target_bucket_id=data.target_bucket_id,
            
            quantity_base=data.quantity_base,
            
            movement_type=data.movement_type,
            
            reference_type=data.reference_type,
            reference_id=data.reference_id,
            
            unit_cost_base=data.unit_cost_base,
            total_cost=data.total_cost,
            
            notes=data.notes,
            
            created_at=datetime.now(timezone.utc),
        )

        created = self.stock_repo.create(movement)

        self._update_to_product_stock(
            sucursal_id=data.sucursal_id,
            product_id=data.product_id,
            inventory_bucket_id=bucket_id,
            movement_type=data.movement_type,
            quantity_base=data.quantity_base,
            incoming_unit_base_cost=incoming_unit_base_cost,
        )

        return created

    # ======================================================
    # CONSULTAS
    # ======================================================
    def get_movement(self, stock_movement_id: int) -> Optional[StockMovement]:
        return self.stock_repo.get(stock_movement_id)

    def list_all(self) -> List[StockMovement]:
        return self.stock_repo.list_all()

    def list_by_sucursal(self, sucursal_id: int) -> List[StockMovement]:
        return self.stock_repo.list_by_sucursal(sucursal_id)

    def sum_quantity_before_date(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
        before_date: datetime
    ) -> Decimal:
        return self.stock_repo.sum_quantity_before_date(
            sucursal_id=sucursal_id,
            product_id=product_id,
            inventory_bucket_id=inventory_bucket_id,
            before_date=before_date,
        )

    def get_movements_by_date(
        self,
        sucursal_id: int,
        product_id: int,
        start_date: datetime,
        end_date: datetime
    ):
        return self.stock_repo.get_movements_by_date(
            sucursal_id=sucursal_id,
            product_id=product_id,
            start_date=start_date,
            end_date=end_date,
        )

    def get_current_stock_all_products(self, sucursal_id: int):
        return self.stock_repo.get_current_stock_all_products(sucursal_id)

    def get_movement_history(self, sucursal_id: int, product_id: int):
        return self.stock_repo.get_movement_history(
            sucursal_id=sucursal_id,
            product_id=product_id,
        )

    # ======================================================
    # STOCK ACTUAL POR BUCKET
    # ======================================================
    def get_current_stock(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
    ) -> Decimal:
        stock = self.ps_repo.get_by_sucursal_product_and_bucket(
            sucursal_id=sucursal_id,
            product_id=product_id,
            inventory_bucket_id=inventory_bucket_id,
        )
        if not stock:
            return Decimal("0")
        return Decimal(str(stock.quantity_base))
    
    # ======================================================
    # EVENTOS DE NEGOCIO
    # ======================================================
    def register_initial_stock(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
        quantity_base: Decimal,
        user_id: int,
        initial_load_id: int,
        incoming_unit_base_cost: Optional[Decimal] = None,
    ):
        """
        Registra inventario inicial confirmado.
        """
        data = StockMovementCreate(
            sucursal_id=sucursal_id,
            product_id=product_id,
            source_bucket_id=None,
            target_bucket_id=inventory_bucket_id,
            quantity_base=quantity_base,
            movement_type=MovementType.INITIAL_STOCK,
            reference_type=ReferenceType.INITIAL_LOAD,
            reference_id=initial_load_id,
        )
        return self._create_movement(
            data, 
            user_id,
            incoming_unit_base_cost=incoming_unit_base_cost
        )

    def register_product_purchase(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
        quantity_base: Decimal,
        unit_cost_base: Decimal,
        total_cost: Decimal,
        user_id: int,
        purchase_id: Optional[int],
    ):
        """
        Registra entrada de stock por compra.
        """
        data = StockMovementCreate(
            sucursal_id=sucursal_id,
            product_id=product_id,
            
            source_bucket_id=None,
            target_bucket_id=inventory_bucket_id,
            
            quantity_base=quantity_base,
            
            movement_type=MovementType.PURCHASE,
            
            reference_type=ReferenceType.PURCHASE,
            reference_id=purchase_id,
            
            unit_cost_base=unit_cost_base,
            total_cost=total_cost
        )
        return self._create_movement(data, user_id)

    def register_sale(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
        quantity_base: Decimal,
        user_id: int,
        sale_id: int,
    ):
        """
        Registra salida de stock por venta.
        """
        current = self.get_current_stock(sucursal_id, product_id, inventory_bucket_id)
        if current < quantity_base:
            raise ValueError("Stock insuficiente en ese bucket para registrar venta")
        
        data = StockMovementCreate(
            sucursal_id=sucursal_id,
            product_id=product_id,
            source_bucket_id=inventory_bucket_id,
            target_bucket_id=None,
            quantity_base=quantity_base,
            movement_type=MovementType.SALE,
            reference_type=ReferenceType.SALE,
            reference_id=sale_id,
        )
        return self._create_movement(data, user_id)

    def register_production_in(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
        quantity_base: Decimal,
        user_id: int,
        production_id: Optional[int] = None,
    ):
        """
        Registra entrada de stock por producción terminada.
        """
        data = StockMovementCreate(
            sucursal_id=sucursal_id,
            product_id=product_id,
            source_bucket_id=None,
            target_bucket_id=inventory_bucket_id,
            quantity_base=quantity_base,
            movement_type=MovementType.PRODUCTION_IN,
            reference_type=ReferenceType.PRODUCTION,
            reference_id=production_id,
        )
        return self._create_movement(data, user_id)

    def register_production_out(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
        quantity_base: Decimal,
        user_id: int,
        production_id: Optional[int] = None,
    ):
        """
        Registra salida de stock por consumo en producción.
        """
        current = self.get_current_stock(sucursal_id, product_id, inventory_bucket_id)
        if current < quantity_base:
            raise ValueError("Stock insuficiente en ese bucket para registrar salida de producción")

        data = StockMovementCreate(
            sucursal_id=sucursal_id,
            product_id=product_id,
            source_bucket_id=inventory_bucket_id,
            target_bucket_id=None,
            quantity_base=quantity_base,
            movement_type=MovementType.PRODUCTION_OUT,
            reference_type=ReferenceType.PRODUCTION,
            reference_id=production_id,
        )
        return self._create_movement(data, user_id)

    def register_internal_use(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
        quantity_base: Decimal,
        user_id: int
    ):
        """
        Registra salida por consumo interno.
        """
        current_stock = self.get_current_stock(sucursal_id, product_id, inventory_bucket_id)
        if current_stock < quantity_base:
            raise ValueError("Stock insuficiente en ese bucket para uso interno")

        data = StockMovementCreate(
            sucursal_id=sucursal_id,
            product_id=product_id,
            source_bucket_id=inventory_bucket_id,
            target_bucket_id=None,
            quantity_base=quantity_base,
            movement_type=MovementType.INTERNAL_CONSUMPTION,
            reference_type=ReferenceType.MANUAL,
            reference_id=None,
        )
        return self._create_movement(data, user_id)

    def register_waste(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
        quantity_base: Decimal,
        user_id: int,
    ):
        """
        Registra salida por merma.
        """
        current = self.get_current_stock(sucursal_id, product_id, inventory_bucket_id)
        if current < quantity_base:
            raise ValueError("Stock insuficiente en ese bucket para registrar merma")

        data = StockMovementCreate(
            sucursal_id=sucursal_id,
            product_id=product_id,
            source_bucket_id=inventory_bucket_id,
            target_bucket_id=None,
            quantity_base=quantity_base,
            movement_type=MovementType.WASTE,
            reference_type=ReferenceType.MANUAL,
            reference_id=None,
        )
        return self._create_movement(data, user_id)

    def register_gift(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
        quantity_base: Decimal,
        user_id: int,
    ):
        """
        Registra salida por regalo.
        """
        current = self.get_current_stock(sucursal_id, product_id, inventory_bucket_id)
        if current < quantity_base:
            raise ValueError("Stock insuficiente en ese bucket para registrar regalo")

        data = StockMovementCreate(
            sucursal_id=sucursal_id,
            product_id=product_id,
            source_bucket_id=inventory_bucket_id,
            target_bucket_id=None,
            quantity_base=quantity_base,
            movement_type=MovementType.GIFT,
            reference_type=ReferenceType.MANUAL,
            reference_id=None,
        )
        return self._create_movement(data, user_id)

    def register_adjustment(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
        quantity_base: Decimal,
        user_id: int,
    ):
        """
        Registra un ajuste manual de stock.
        Puede ser positivo o negativo.
        """
        data = StockMovementCreate(
            sucursal_id=sucursal_id,
            product_id=product_id,
            source_bucket_id=None,
            target_bucket_id=inventory_bucket_id,
            quantity_base=quantity_base,
            movement_type=MovementType.ADJUSTMENT,
            reference_type=ReferenceType.MANUAL,
            reference_id=None,
        )
        return self._create_movement(data, user_id)

    # ======================================================
    # STOCK ACTUAL
    # ======================================================
    # def get_current_stock(self, sucursal_id: int, product_id: int) -> Decimal:
    #     """
    #     Calcula el stock actual del producto en una sucursal
    #     a partir de los movimientos registrados.
    #     """
    #     SIGNS = {
    #         MovementType.INITIAL_STOCK: Decimal("1"),
    #         MovementType.PURCHASE: Decimal("1"),
    #         MovementType.PRODUCTION_IN: Decimal("1"),
    #         MovementType.SALE: Decimal("-1"),
    #         MovementType.PRODUCTION_OUT: Decimal("-1"),
    #         MovementType.INTERNAL_CONSUMPTION: Decimal("-1"),
    #         MovementType.WASTE: Decimal("-1"),
    #         MovementType.GIFT: Decimal("-1"),
    #         MovementType.ADJUSTMENT: None,  # el ajuste ya viene con signo real
    #     }

    #     rows = self.stock_repo.get_grouped_movements(sucursal_id, product_id)

    #     total = Decimal("0")
    #     for movement_type_raw, qty in rows:
    #         if qty is None:
    #             continue

    #         if not isinstance(qty, Decimal):
    #             qty = Decimal(str(qty))

    #         movement_type = MovementType(movement_type_raw)
    #         sign = SIGNS.get(movement_type)

    #         if sign is None:
    #             total += qty
    #         else:
    #             total += sign * qty

    #     return total