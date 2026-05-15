from fastapi import HTTPException
from sqlmodel import Session
from typing import Optional
from decimal import Decimal, ROUND_HALF_UP

from app.repositories.inventory_initial_load_repository import InventoryInitialLoadRepository
from app.repositories.user_sucursal_repository import UserSucursalRepository
from app.schemas.inventory_initial_load import InventoryInitialLoadCreate, InventoryInitialLoadUpdate
from app.models.inventory_initial_load import InventoryInitialLoadStatus
from app.services.sucursal_service import SucursalService
from app.services.stock_movement_service import StockMovementService
from app.services.product_stock_service import ProductStockService


class InventoryInitialLoadService:

    def __init__(self, db: Session):
        self.db = db
        self.repo = InventoryInitialLoadRepository(db)
        self.user_sucursal_repo = UserSucursalRepository(db)
        self.sucursal_service = SucursalService(db)
        self.stock_movement_service = StockMovementService(db)
        self.product_stock_service = ProductStockService(db)


    def _resolve_sucursal_id(self, current_user, requested_sucursal_id: int | None = None) -> int:
        context = current_user["context"]

        if context["is_superadmin"]:
            if not requested_sucursal_id:
                raise HTTPException(status_code=400, detail="Superadmin debe especificar sucursal")
            return requested_sucursal_id

        sucursal = context.get("sucursal")
        if not sucursal:
            raise HTTPException(status_code=400, detail="Sucursal no válida")
        return sucursal["id"]

    def create(self, data: InventoryInitialLoadCreate, current_user):
        context = current_user["context"]
        user = current_user["user"]

        sucursal_id = self._resolve_sucursal_id(current_user, data.sucursal_id)

        sucursal = self.sucursal_service.get_sucursal(sucursal_id)
        if not sucursal:
            raise HTTPException(status_code=400, detail="Sucursal no válida")
        if not sucursal.is_active:
            raise HTTPException(status_code=400, detail="Sucursal inactiva")

        user_sucursal = self.user_sucursal_repo.get_active(
            user_id=user.id,
            sucursal_id=sucursal_id
        )
        if not user_sucursal:
            raise HTTPException(
                status_code=404,
                detail="El usuario no tiene asignación activa en la sucursal"
            )

        # 1) Si ya existe un draft para la sucursal, devolverlo
        existing_draft = self.repo.get_current_draft_by_sucursal(sucursal_id)
        if existing_draft:
            return existing_draft

        # 2) Si ya existe una carga confirmada, no permitir otra
        if self.repo.exists_confirmed_by_sucursal(sucursal_id):
            raise HTTPException(
                status_code=400,
                detail="La sucursal ya tiene una carga inicial confirmada. Use ajustes de inventario para correcciones."
            )

        # 3) Crear nueva solo si no existe draft ni confirmed
        return self.repo.create(
            sucursal_id=sucursal_id,
            user_sucursal_id=user_sucursal.id,  # type: ignore
            notes=data.notes
        )

    def get_current_draft(self, current_user, sucursal_id: int | None = None):
        target_sucursal_id = self._resolve_sucursal_id(current_user, sucursal_id)
        return self.repo.get_current_draft_by_sucursal(target_sucursal_id)

    def get(self, load_id: int):
        obj = self.repo.get(load_id)
        if not obj:
            raise HTTPException(status_code=404, detail="Carga inicial no encontrada")
        return obj

    def list(self, sucursal_id=None):
        return self.repo.list(sucursal_id)

    def update(self, load_id: int, data: InventoryInitialLoadUpdate):
        obj = self.get(load_id)

        if obj.status != InventoryInitialLoadStatus.DRAFT:
            raise HTTPException(
                status_code=400,
                detail="No se puede modificar una carga inicial confirmada o cancelada."
            )

        return self.repo.update(obj, data)

    def delete(self, load_id: int):
        obj = self.get(load_id)

        if obj.status != InventoryInitialLoadStatus.DRAFT:
            raise HTTPException(
                status_code=400,
                detail="No se puede eliminar una carga inicial confirmada o cancelada."
            )

        self.repo.delete(obj)

    def _round_6(self, value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    
    
    def confirm(self, load_id: int):
        obj = self.get(load_id)

        if obj.status != InventoryInitialLoadStatus.DRAFT:
            raise HTTPException(
                status_code=400,
                detail="Carga inicial ya procesada"
            )

        if not obj.items:
            raise HTTPException(
                status_code=400,
                detail="No se puede confirmar una carga inicial sin artículos."
            )

        try:
            if self.stock_movement_service.stock_repo.exists_reference(
                reference_type="INITIAL_LOAD",
                reference_id=obj.id # type: ignore
            ):
                raise HTTPException(
                    status_code=400,
                    detail="La carga inicial ya generó movimientos de stock"
                )

            for item in obj.items:
                quantity_base = Decimal(str(item.quantity_base))
                conversion_factor = Decimal(str(item.conversion_factor))
                unit_cost_without_tax = Decimal(str(item.unit_cost_without_tax))

                if conversion_factor <= 0:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Factor de conversión inválido para el item {item.id}"
                    )

                if quantity_base <= 0:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Cantidad base inválida para el item {item.id}"
                    )

                incoming_unit_base_cost = self._round_6(
                    unit_cost_without_tax / conversion_factor
                )

                self.stock_movement_service.register_initial_stock(
                    sucursal_id=obj.sucursal_id,
                    product_id=item.product_id,
                    inventory_bucket_id=item.inventory_bucket_id,
                    quantity_base=quantity_base,
                    user_id=obj.user_sucursal.user_id if obj.user_sucursal else 0,  # type: ignore
                    initial_load_id=obj.id, # type: ignore
                    incoming_unit_base_cost=incoming_unit_base_cost,
                )

            obj.status = InventoryInitialLoadStatus.CONFIRMED
            self.db.add(obj)
            self.db.commit()
            self.db.refresh(obj)

            return obj

        except Exception:
            self.db.rollback()
            raise

    def cancel(self, load_id: int):
        obj = self.get(load_id)

        if obj.status != InventoryInitialLoadStatus.DRAFT:
            raise HTTPException(
                status_code=400,
                detail="Solo se pueden cancelar las cargas iniciales preliminares."
            )

        obj.status = InventoryInitialLoadStatus.CANCELLED
        return self.repo.save(obj)
    
