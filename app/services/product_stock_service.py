from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from fastapi import HTTPException
from sqlmodel import Session

from app.repositories.product_stock_repository import ProductStockRepository
from app.repositories.product_repository import ProductRepository
from app.schemas.product_stock import (
    ProductStockRead,
    ProductStockListResponse,
    ProductStockSummaryRow,
    ProductStockConfigUpdate
)


class ProductStockService:
    """
    Servicio para consultar y actualizar stock actual por sucursal.
    """

    def __init__(self, db: Session):
        self.db = db
        self.repo = ProductStockRepository(db)
        self.product_repo = ProductRepository(db)

    def _round_6(self, value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)

    # ======================================================
    # CONSULTAS
    # ======================================================
    def get_stock(self, stock_id: int) -> ProductStockRead:
        obj = self.repo.get(stock_id)
        if not obj:
            raise HTTPException(status_code=404, detail="Stock no encontrado")
        return ProductStockRead.model_validate(obj, from_attributes=True)

    def get_by_sucursal_and_product(
        self, 
        sucursal_id: int, 
        product_id: int,
        inventory_bucket_id: int
    ) -> ProductStockRead:
        
        obj = self.repo.get_by_sucursal_product_and_bucket(
            sucursal_id, 
            product_id,
            inventory_bucket_id
        
        )
        if not obj:
            raise HTTPException(
                status_code=404,
                detail="Stock no encontrado en ese bucket",
            )
        return ProductStockRead.model_validate(obj, from_attributes=True)

    def list_by_sucursal(self, sucursal_id: int) -> list[ProductStockRead]:
        rows = self.repo.list_by_sucursal(sucursal_id)
        return [ProductStockRead.model_validate(r, from_attributes=True) for r in rows]

    def list_table_by_sucursal(
        self,
        sucursal_id: int,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> ProductStockListResponse:

        rows, total = self.repo.list_table_by_sucursal(
            sucursal_id=sucursal_id,
            search=search,
            skip=skip,
            limit=limit,
        )

        return ProductStockListResponse(
            items=[
                ProductStockSummaryRow(
                    id=row.id,
                    sucursal_id=row.sucursal_id,
                    product_id=row.product_id,
                    product_name=row.product_name,
                    base_unit=row.base_unit,
                    inventory_bucket_id=row.inventory_bucket_id,
                    inventory_bucket_name=row.inventory_bucket_name,
                    inventory_bucket_code=row.inventory_bucket_code,
                    quantity_base=row.quantity_base,
                    avg_cost=row.avg_cost,
                    min_stock=row.min_stock,
                    reorder_point=row.reorder_point,
                    reorder_quantity=row.reorder_quantity,
                    updated_at=row.updated_at,
                )
                for row in rows
            ],
            total=total,
        )

    # ======================================================
    # ACTUALIZACIÓN INTERNA DE STOCK
    # ======================================================
    def add_stock(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
        incoming_quantity_base: Decimal,
        incoming_unit_base_cost: Optional[Decimal] = None,
    ):

        if incoming_quantity_base <= 0:
            raise HTTPException(status_code=400, detail="Cantidad inválida")

        product = self.product_repo.get(product_id)
        if not product:
            raise HTTPException(status_code=404, detail="Producto no encontrado")

        stock = self.repo.get_by_sucursal_product_and_bucket(
            sucursal_id,
            product_id,
            inventory_bucket_id
        )

        # NUEVO
        if not stock:
            avg_cost = self._round_6(incoming_unit_base_cost) if incoming_unit_base_cost else None

            return self.repo.create(
                sucursal_id=sucursal_id,
                product_id=product_id,
                inventory_bucket_id=inventory_bucket_id,
                quantity_base=incoming_quantity_base,
                avg_cost=avg_cost,
            )

        current_qty = Decimal(str(stock.quantity_base))
        new_qty = current_qty + incoming_quantity_base

        if incoming_unit_base_cost is not None:
            current_avg_cost = Decimal(str(stock.avg_cost or 0))

            if current_qty <= 0:
                new_avg_cost = incoming_unit_base_cost
            else:
                new_avg_cost = (
                    (current_qty * current_avg_cost)
                    + (incoming_quantity_base * incoming_unit_base_cost)
                ) / new_qty

            stock.avg_cost = self._round_6(new_avg_cost)

        stock.quantity_base = new_qty
        return self.repo.save(stock)

    def subtract_stock(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
        outgoing_quantity_base: Decimal,
    ):

        if outgoing_quantity_base <= 0:
            raise HTTPException(status_code=400, detail="Cantidad inválida")

        stock = self.repo.get_by_sucursal_product_and_bucket(
            sucursal_id,
            product_id,
            inventory_bucket_id
        )

        if not stock:
            raise HTTPException(status_code=404, detail="No hay stock en ese bucket")

        current_qty = Decimal(str(stock.quantity_base))

        if current_qty < outgoing_quantity_base:
            raise HTTPException(status_code=400, detail="Stock insuficiente")

        stock.quantity_base = current_qty - outgoing_quantity_base
        return self.repo.save(stock)

    def apply_adjustment(
        self,
        sucursal_id: int,
        product_id: int,
        inventory_bucket_id: int,
        quantity_delta: Decimal,
    ):

        stock = self.repo.get_by_sucursal_product_and_bucket(
            sucursal_id,
            product_id,
            inventory_bucket_id
        )

        if not stock:
            if quantity_delta < 0:
                raise HTTPException(status_code=400, detail="No hay stock")

            return self.repo.create(
                sucursal_id=sucursal_id,
                product_id=product_id,
                inventory_bucket_id=inventory_bucket_id,
                quantity_base=quantity_delta,
                avg_cost=None,
            )

        new_qty = Decimal(str(stock.quantity_base)) + quantity_delta

        if new_qty < 0:
            raise HTTPException(status_code=400, detail="Stock negativo")

        stock.quantity_base = new_qty
        return self.repo.save(stock)
    
    def update_config(
        self,
        stock_id: int,
        data: ProductStockConfigUpdate
    ):

        stock = self.repo.get(stock_id)

        if not stock:
            raise HTTPException(status_code=404, detail="Stock no encontrado")

        if data.min_stock is not None:
            stock.min_stock = data.min_stock

        if data.reorder_point is not None:
            stock.reorder_point = data.reorder_point

        if data.reorder_quantity is not None:
            stock.reorder_quantity = data.reorder_quantity

        return self.repo.save(stock)