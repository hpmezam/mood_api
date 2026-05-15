from datetime import date
from typing import List, Optional

from sqlmodel import Session

from app.models.production import Production
from app.models.production_consumption import ProductionConsumption
from app.models.production_output import ProductionOutput
from app.repositories.production_repository import ProductionRepository
from app.repositories.user_sucursal_repository import UserSucursalRepository
from app.repositories.inventory_bucket_repository import InventoryBucketRepository
from app.schemas.production import (
    ProductionConsumptionResponse,
    ProductionCreate,
    ProductionDailyRow,
    ProductionOutputResponse,
    ProductionReportRow,
    ProductionReportSummaryRow,
    ProductionResponse,
    ProductionUpdate,
)
from app.services.stock_movement_service import StockMovementService


class ProductionService:
    def __init__(self, db: Session):
        self.db = db
        self.production_repo = ProductionRepository(db)
        self.stock_service = StockMovementService(db)
        self.user_sucursal_repo = UserSucursalRepository(db)
        self.inventory_bucket_repository = InventoryBucketRepository(db)

    def _resolve_user_sucursal(self, current_user):
        context = current_user["context"]
        user = current_user["user"]

        if context["is_superadmin"]:
            raise ValueError("Superadmin no puede operar producciones sin sucursal activa.")

        sucursal_id = context["sucursal"]["id"]

        user_sucursal = self.user_sucursal_repo.get_active(
            user_id=user.id,
            sucursal_id=sucursal_id,
        )
        if not user_sucursal:
            raise ValueError("El usuario no tiene asignación activa en la sucursal actual.")

        return user_sucursal

    def _validate_consumption_stock(self, sucursal_id: int, consumptions, bucket_id: int):
        errores = []

        for item in consumptions:
            stock_actual = self.stock_service.get_current_stock(
                sucursal_id=sucursal_id,
                product_id=item.product_id,
                inventory_bucket_id=bucket_id,
            )

            if stock_actual < item.quantity_base:
                errores.append(
                    f"Producto {item.product_id}: stock actual {stock_actual}, requerido {item.quantity_base}"
                )

        if errores:
            raise ValueError("Stock insuficiente para producción: " + " | ".join(errores))

    def _to_response(self, production: Production) -> ProductionResponse:
        return ProductionResponse(
            id=production.id,  # type: ignore
            user_sucursal_id=production.user_sucursal_id,
            production_date=production.production_date,
            notes=production.notes,
            created_at=production.created_at,
            consumptions=[
                ProductionConsumptionResponse(
                    id=item.id,  # type: ignore
                    production_id=item.production_id,
                    product_id=item.product_id,
                    product_name=item.product.name if item.product else f"Producto {item.product_id}",
                    base_unit=item.product.base_unit.value if item.product and item.product.base_unit else "",
                    quantity_base=item.quantity_base,
                )
                for item in production.consumptions
            ],
            outputs=[
                ProductionOutputResponse(
                    id=item.id,  # type: ignore
                    production_id=item.production_id,
                    product_id=item.product_id,
                    product_name=item.product.name if item.product else f"Producto {item.product_id}",
                    base_unit=item.product.base_unit.value if item.product and item.product.base_unit else "",
                    quantity_base=item.quantity_base,
                )
                for item in production.outputs
            ],
        )

    def create_production(self, production_data: ProductionCreate, current_user) -> ProductionResponse:
        try:
            

            user_sucursal = self._resolve_user_sucursal(current_user)
            sucursal_id = user_sucursal.sucursal_id
            
            production_bucket = self.inventory_bucket_repository.get_by_code_and_sucursal(
                code="PRODUCTION",
                sucursal_id=sucursal_id
            )
            
            sales_bucket = self.inventory_bucket_repository.get_by_code_and_sucursal(
                code="SALE",
                sucursal_id=sucursal_id
            )

            self._validate_consumption_stock(sucursal_id, production_data.consumptions, production_bucket.id) # type: ignore

            production = Production(
                user_sucursal_id=user_sucursal.id, # type: ignore
                production_date=production_data.production_date, # type: ignore
                notes=production_data.notes,
            )

            self.db.add(production)
            self.db.flush()

            for item in production_data.consumptions:
                production.consumptions.append(
                    ProductionConsumption(
                        product_id=item.product_id,
                        quantity_base=item.quantity_base,
                    ) # type: ignore
                )

            for item in production_data.outputs:
                production.outputs.append(
                    ProductionOutput(
                        product_id=item.product_id,
                        quantity_base=item.quantity_base,
                    ) # type: ignore
                )

            self.db.flush()

            for item in production.consumptions:
                self.stock_service.register_production_out(
                    sucursal_id=sucursal_id,
                    product_id=item.product_id,
                    inventory_bucket_id=production_bucket.id, # type: ignore
                    quantity_base=item.quantity_base,
                    user_id=user_sucursal.user_id,
                    production_id=production.id,
                )

            for item in production.outputs:
                self.stock_service.register_production_in(
                    sucursal_id=sucursal_id,
                    product_id=item.product_id,
                    inventory_bucket_id=sales_bucket.id,    # type: ignore
                    quantity_base=item.quantity_base,
                    user_id=user_sucursal.user_id,
                    production_id=production.id,
                )

            self.db.commit()
            self.db.refresh(production)

            production_db = self.production_repo.get(production.id) # type: ignore
            if not production_db:
                raise ValueError("No se pudo recargar la producción creada")

            return self._to_response(production_db)

        except Exception:
            self.db.rollback()
            raise

    def get_production(self, production_id: int) -> Optional[ProductionResponse]:
        production = self.production_repo.get(production_id)
        if not production:
            raise ValueError("Producción no encontrada")
        return self._to_response(production)

    def get_all_productions(self, skip: int = 0, limit: int = 100) -> List[ProductionResponse]:
        productions = self.production_repo.get_all(skip=skip, limit=limit)
        return [self._to_response(prod) for prod in productions]

    def update_production(
        self,
        production_id: int,
        production_data: ProductionUpdate,
        current_user,
    ) -> ProductionResponse:
        production = self.production_repo.get(production_id)
        if not production:
            raise ValueError("Producción no encontrada")

        try:
            user_sucursal = self._resolve_user_sucursal(current_user)

            if production.user_sucursal_id != user_sucursal.id:
                raise ValueError("No autorizado para modificar esta producción.")

            if production_data.production_date is not None:
                production.production_date = production_data.production_date

            if production_data.notes is not None:
                production.notes = production_data.notes

            replace_consumptions = production_data.consumptions is not None
            replace_outputs = production_data.outputs is not None

            if replace_consumptions:
                self._validate_consumption_stock(
                    user_sucursal.sucursal_id,
                    production_data.consumptions,
                )

                self.production_repo.delete_consumptions(production)
                for item in production_data.consumptions or []:
                    production.consumptions.append(
                        ProductionConsumption(
                            product_id=item.product_id,
                            quantity_base=item.quantity_base,
                        ) # type: ignore
                    ) 

            if replace_outputs:
                self.production_repo.delete_outputs(production)
                for item in production_data.outputs or []:
                    production.outputs.append(
                        ProductionOutput(
                            product_id=item.product_id,
                            quantity_base=item.quantity_base,
                        ) # type: ignore
                    )

            updated_production = self.production_repo.update(production)
            return self._to_response(updated_production)

        except Exception:
            self.db.rollback()
            raise

    def delete_production(self, production_id: int) -> None:
        production = self.production_repo.get(production_id)
        if not production:
            raise ValueError("Producción no encontrada")

        try:
            self.production_repo.delete(production)
        except Exception:
            self.db.rollback()
            raise

    def get_production_report(self, **filters):
        rows = self.production_repo.get_production_report(**filters)

        return [
            ProductionReportRow(
                id=row[0],
                date=row[1].date(),
                product=row[2],
                quantity=float(row[3] or 0),
                person=row[4],
            )
            for row in rows
        ]

    def get_summary(
        self,
        sucursal_id: int,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        product_id: Optional[int] = None,
        person_id: Optional[int] = None,
        limit: int = 50,
    ) -> List[ProductionReportSummaryRow]:
        rows = self.production_repo.summary_by_product(
            sucursal_id=sucursal_id,
            date_from=date_from,
            date_to=date_to,
            product_id=product_id,
            person_id=person_id,
            limit=limit,
        )

        return [
            ProductionReportSummaryRow(
                product_id=pid, # type: ignore
                product=pname,
                total_quantity=float(total_qty or 0),
                batches=int(batches or 0),
            )
            for (pid, pname, total_qty, batches) in rows
        ]

    def get_daily_summary(
        self,
        sucursal_id: int,
        target_date: Optional[date] = None,
        person_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> List[ProductionDailyRow]:
        rows = self.production_repo.get_daily_summary(
            sucursal_id=sucursal_id,
            target_date=target_date,
            person_id=person_id,
            skip=skip,
            limit=limit,
        )

        return [
            ProductionDailyRow(
                id=row[0],
                date=row[1],
                consumptions_count=int(row[2] or 0),
                outputs_count=int(row[3] or 0),
                person=row[4],
            )
            for row in rows
        ]