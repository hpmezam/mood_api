from decimal import Decimal, ROUND_HALF_UP
from fastapi import HTTPException
from sqlmodel import Session

from app.repositories.inventory_initial_load_item_repository import InventoryInitialLoadItemRepository
from app.repositories.inventory_initial_load_repository import InventoryInitialLoadRepository
from app.repositories.product_repository import ProductRepository
from app.repositories.product_presentation_repository import ProductPresentationRepository
from app.repositories.inventory_bucket_repository import InventoryBucketRepository

from app.schemas.inventory_initial_load_item import (
    InventoryInitialLoadItemCreate,
    InventoryInitialLoadItemUpdate,
    InventoryInitialLoadItemTableRow,
    InventoryInitialLoadItemsTableResponse,
)
from app.models.inventory_initial_load import InventoryInitialLoadStatus
from app.models.inventory_initial_load_item import InventoryInitialLoadItem


class InventoryInitialLoadItemService:

    def __init__(self, db: Session):
        self.db = db
        self.repo = InventoryInitialLoadItemRepository(db)
        self.load_repo = InventoryInitialLoadRepository(db)
        self.product_repo = ProductRepository(db)
        self.presentation_repo = ProductPresentationRepository(db)
        self.bucket_repo = InventoryBucketRepository(db)

    def _round_3(self, value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)

    def _round_4(self, value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    def _validate_load_draft(self, initial_load_id: int):
        initial_load = self.load_repo.get(initial_load_id)
        if not initial_load:
            raise HTTPException(status_code=404, detail="Carga inicial no encontrada")

        if initial_load.status != InventoryInitialLoadStatus.DRAFT:
            raise HTTPException(
                status_code=400,
                detail="Solo se pueden modificar las cargas iniciales preliminares."
            )

        return initial_load

    def _validate_product_and_presentation(self, product_id: int, product_presentation_id: int):
        product = self.product_repo.get(product_id)
        if not product:
            raise HTTPException(status_code=404, detail="Producto no encontrado")

        presentation = self.presentation_repo.get(product_presentation_id)
        if not presentation:
            raise HTTPException(status_code=404, detail="Presentación del producto no encontrada")

        if presentation.product_id != product_id:
            raise HTTPException(
                status_code=400,
                detail="La presentación seleccionada no pertenece al producto."
            )

        if not product.is_active:
            raise HTTPException(status_code=400, detail="El producto está inactivo")

        if not presentation.is_active:
            raise HTTPException(status_code=400, detail="La presentación del producto está inactiva.")

        return product, presentation
    
    def _validate_bucket(self, initial_load, inventory_bucket_id: int):
        bucket = self.bucket_repo.get(inventory_bucket_id)
        if not bucket:
            raise HTTPException(
                status_code=404, 
                detail="Bucket de inventario no encontrado"
            )
            
        if bucket.sucursal_id != initial_load.sucursal_id:
            raise HTTPException(
                status_code=400,
                detail="El bucket seleccionado no pertenece a la sucursal de la carga inicial."
            )
            
        if not bucket.is_active:
            raise HTTPException(
                status_code=400,
                detail="El bucket seleccionado está inactivo."
            )
            
        return bucket

    def create(self, initial_load_id: int, data: InventoryInitialLoadItemCreate):
        initial_load = self._validate_load_draft(initial_load_id)
        self._validate_product_and_presentation(data.product_id, data.product_presentation_id)
        self._validate_bucket(initial_load, data.inventory_bucket_id)

        existing = self.repo.get_by_load_presentation_and_bucket(
            initial_load_id=initial_load_id,
            product_presentation_id=data.product_presentation_id,
            inventory_bucket_id=data.inventory_bucket_id
        )
        if existing:
            raise HTTPException(
                status_code=400,
                detail="Esta presentación ya está registrada en ese bucket para la carga inicial."
            )

        quantity = Decimal(str(data.quantity))
        unit_cost_without_tax = Decimal(str(data.unit_cost_without_tax))

        presentation = self.presentation_repo.get(data.product_presentation_id)
        conversion_factor = Decimal(str(presentation.conversion_factor))  # type: ignore

        quantity_base = self._round_3(quantity * conversion_factor)
        total_cost = self._round_4(quantity * unit_cost_without_tax)

        item = InventoryInitialLoadItem(
            initial_load_id=initial_load_id,
            product_id=data.product_id,
            product_presentation_id=data.product_presentation_id,
            inventory_bucket_id=data.inventory_bucket_id,
            quantity=quantity,
            conversion_factor=conversion_factor,
            quantity_base=quantity_base,
            unit_cost_without_tax=unit_cost_without_tax,
            total_cost=total_cost,
        )

        return self.repo.create(item)

    def list_by_initial_load(self, initial_load_id: int):
        initial_load = self.load_repo.get(initial_load_id)
        if not initial_load:
            raise HTTPException(status_code=404, detail="Carga inicial no encontrada")

        return self.repo.list_by_initial_load(initial_load_id)

    def get_table(
        self,
        initial_load_id: int,
        search: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> InventoryInitialLoadItemsTableResponse:
        initial_load = self.load_repo.get(initial_load_id)
        if not initial_load:
            raise HTTPException(status_code=404, detail="Carga inicial no encontrada")

        rows, total_filtered, total_valued_amount = self.repo.get_table_rows(
            initial_load_id=initial_load_id,
            search=search,
            skip=skip,
            limit=limit,
        )

        return InventoryInitialLoadItemsTableResponse(
            items=[
                InventoryInitialLoadItemTableRow(
                    id=row.id,
                    product_id=row.product_id,
                    product_name=row.product_name,
                    
                    product_presentation_id=row.product_presentation_id,
                    presentation_name=row.presentation_name,
                    barcode=row.barcode,
                    
                    inventory_bucket_id=row.inventory_bucket_id,
                    inventory_bucket_name=row.inventory_bucket_name,
                    inventory_bucket_code=row.inventory_bucket_code,
                    
                    quantity=row.quantity,
                    conversion_factor=row.conversion_factor,
                    quantity_base=row.quantity_base,
                    
                    unit_cost_without_tax=row.unit_cost_without_tax,
                    total_cost=row.total_cost,
                )
                for row in rows
            ],
            total=total_filtered,
            total_valued_amount=total_valued_amount,
        )

    def get(self, item_id: int):
        item = self.repo.get(item_id)
        if not item:
            raise HTTPException(status_code=404, detail="No se encontró el elemento de carga inicial.")
        return item

    def update(self, item_id: int, data: InventoryInitialLoadItemUpdate):
        item = self.get(item_id)
        initial_load = self._validate_load_draft(item.initial_load_id)
        
        new_bucket_id = (
            data.inventory_bucket_id 
            if data.inventory_bucket_id is not None 
            else item.inventory_bucket_id
        )
        
        self._validate_bucket(initial_load, new_bucket_id)
        
        existing = self.repo.get_by_load_presentation_and_bucket(
            initial_load_id=item.initial_load_id,
            product_presentation_id=item.product_presentation_id,
            inventory_bucket_id=new_bucket_id
        )
        if existing and existing.id != item.id:
            raise HTTPException(
                status_code=400,
                detail="Esta presentación ya está registrada en ese bucket para la carga inicial."
            )

        quantity = Decimal(str(data.quantity)) if data.quantity is not None else Decimal(str(item.quantity))
        unit_cost_without_tax = (
            Decimal(str(data.unit_cost_without_tax))
            if data.unit_cost_without_tax is not None
            else Decimal(str(item.unit_cost_without_tax))
        )

        item.inventory_bucket_id = new_bucket_id
        item.quantity = quantity
        item.unit_cost_without_tax = unit_cost_without_tax
        item.quantity_base = self._round_3(quantity * Decimal(str(item.conversion_factor)))
        item.total_cost = self._round_4(quantity * unit_cost_without_tax)

        return self.repo.save(item)

    def delete(self, item_id: int):
        item = self.get(item_id)
        self._validate_load_draft(item.initial_load_id)
        self.repo.delete(item)