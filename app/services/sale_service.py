from app.schemas.sale import SaleSearch
from app.schemas.sale import SaleResume
from sqlmodel import Session
from decimal import Decimal
from app.api.routes import sale
from app.models.sale import Sale
from app.models.sale_item import SaleItem
from app.models.user import User
from app.models.user_sucursal import UserSucursal
from typing import Optional,List

from app.schemas.sale import SaleCreate, SaleUpdate, SaleResponse, SaleDetailItemResponse, SaleSummaryResponse

from app.repositories.product_presentation_repository import ProductPresentationRepository
from app.repositories.sale_repository import SaleRepository
from app.repositories.inventory_bucket_repository import InventoryBucketRepository
from app.repositories.user_sucursal_repository import UserSucursalRepository
from app.repositories.cash_register_repository import CashRegisterRepository

from app.services.stock_movement_service import StockMovementService
from app.services.cash_register_service import CashRegisterService

from datetime import date
class SaleService:
    """
    Servicio para manejar la lógica de negocio relacionada con Sale.
    Utiliza el SaleRepository para interactuar con la base de datos.
    """
    
    def __init__(self, db:Session):
        self.db = db
        self.repository = SaleRepository(db)
        self.stock_service = StockMovementService(db)
        self.product_presentation_repo = ProductPresentationRepository(db)  # Aquí podrías inicializar el repositorio de ProductPresentation si es necesario
        self.user_sucursal_repo = UserSucursalRepository(db)
        self.inventory_bucket_repository = InventoryBucketRepository(db)
        self.cash_repo = CashRegisterRepository(db)

    def create_sale(
        self,
        sale_data: SaleCreate,
        current_user: User,
        sucursal_id: int
    ) -> SaleResponse:
        try:
            # ---------- Validar UserSucursal ----------
            user_sucursal = self.user_sucursal_repo.get_active(
                user_id=current_user.id,  # type: ignore
                sucursal_id=sucursal_id,
            )
            if not user_sucursal:
                raise ValueError("No autorizado para esta sucursal")

            # ---------- BUCKET DE VENTA ----------
            sales_bucket = self.inventory_bucket_repository.get_by_code_and_sucursal(
                code="SALE",
                sucursal_id=sucursal_id
            )
    
            if not sales_bucket:
                raise ValueError("No existe bucket SALE en esta sucursal")
            
            # ---------- Validar stock ----------
            for item_data in sale_data.sale_items:
                product_presentation = self.product_presentation_repo.get(
                    item_data.product_presentation_id
                )
                if not product_presentation:
                    raise ValueError(
                        f"Presentación de producto {item_data.product_presentation_id} no encontrada"
                    )

                total_base_units = Decimal(str(item_data.quantity)) * Decimal(
                    str(product_presentation.conversion_factor)
                )

                current_stock = self.stock_service.get_current_stock(
                    sucursal_id=user_sucursal.sucursal_id,
                    product_id=product_presentation.product_id,
                    inventory_bucket_id=sales_bucket.id
                )

                if current_stock < total_base_units:
                    raise ValueError(
                        f"Stock insuficiente para la presentación "
                        f"{item_data.product_presentation_id}. "
                        f"Disponible: {current_stock}, "
                        f"Solicitado: {total_base_units}"
                    )
            
            current_cash = self.cash_repo.get_open_by_user_sucursal(user_sucursal.id)
            
            if not current_cash:
                raise ValueError(
                     "No existe una caja abierta para registrar ventas"
                )
            
            # ---------- Crear venta ----------
            sale = Sale(
                user_sucursal_id=user_sucursal.id,
                cash_register_id=current_cash.id,
                payment_method=sale_data.payment_method.value,
                total_amount=Decimal("0.00"),
            )
            self.repository.db.add(sale)
            self.repository.db.flush()

            # ---------- Crear items ----------
            for item_data in sale_data.sale_items:
                product_presentation = self.product_presentation_repo.get(
                    item_data.product_presentation_id
                )
                if not product_presentation:
                    raise ValueError(
                        f"Presentación de producto {item_data.product_presentation_id} no encontrada"
                    )

                quantity = Decimal(str(item_data.quantity))
                conversion_factor = Decimal(str(product_presentation.conversion_factor))
                total_base_units = quantity * conversion_factor

                # sale_price = PRECIO FINAL CON IVA INCLUIDO
                unit_price_with_tax = Decimal(str(product_presentation.sale_price or 0))
                tax_rate = Decimal(str(product_presentation.tax_rate or 0))

                if tax_rate > 0:
                    tax_factor = Decimal("1") + (tax_rate / Decimal("100"))
                    unit_price_without_tax = unit_price_with_tax / tax_factor
                    unit_tax_amount = unit_price_with_tax - unit_price_without_tax
                else:
                    unit_price_without_tax = unit_price_with_tax
                    unit_tax_amount = Decimal("0.00")

                subtotal_without_tax = quantity * unit_price_without_tax
                tax_amount = quantity * unit_tax_amount
                subtotal = quantity * unit_price_with_tax

                sale_item = SaleItem(
                    sale_id=sale.id,  # type: ignore
                    product_presentation_id=item_data.product_presentation_id,
                    quantity=quantity,
                    conversion_factor=conversion_factor,
                    total_base_units=total_base_units,
                    unit_price_without_tax=unit_price_without_tax.quantize(Decimal("0.000001")),
                    tax_rate=tax_rate.quantize(Decimal("0.0001")),
                    unit_tax_amount=unit_tax_amount.quantize(Decimal("0.000001")),
                    unit_price_with_tax=unit_price_with_tax.quantize(Decimal("0.000001")),
                    subtotal_without_tax=subtotal_without_tax.quantize(Decimal("0.01")),
                    tax_amount=tax_amount.quantize(Decimal("0.01")),
                    subtotal=subtotal.quantize(Decimal("0.01")),
                )

                sale.total_amount += subtotal.quantize(Decimal("0.01"))
                self.repository.db.add(sale_item)

            self.repository.db.flush()

            # ---------- Registrar salida de stock ----------
            for item_data in sale_data.sale_items:
                product_presentation = self.product_presentation_repo.get(
                    item_data.product_presentation_id
                )
                if not product_presentation:
                    raise ValueError(
                        f"Presentación de producto {item_data.product_presentation_id} no encontrada"
                    )

                quantity_base = Decimal(str(item_data.quantity)) * Decimal(
                    str(product_presentation.conversion_factor)
                )

                self.stock_service.register_sale(
                    sucursal_id=user_sucursal.sucursal_id,
                    product_id=product_presentation.product_id,
                    quantity_base=quantity_base,
                    user_id=current_user.id,  # type: ignore
                    sale_id=sale.id,  # type: ignore
                    inventory_bucket_id=sales_bucket.id # type: ignore
                )

            self.repository.db.commit()
            self.repository.db.refresh(sale)

            return self.get_sale(sale.id)  # type: ignore

        except Exception as e:
            self.repository.db.rollback()
            raise ValueError(f"Error al crear la venta: {e}")


    #Obtiene una venta con sus items

    def get_sale(self, id: int) -> Optional[SaleResponse]:
        sale = self.repository.get(id)
        if not sale:
            raise ValueError("Venta no encontrada")

        items: list[SaleDetailItemResponse] = []

        subtotal_0 = Decimal("0.00")
        subtotal_15 = Decimal("0.00")
        tax_15 = Decimal("0.00")

        for item in sale.sale_items:
            presentation = item.product_presentation
            product = presentation.product if presentation else None

            if not presentation or not product:
                raise ValueError(
                    f"No se pudo resolver la presentación/producto del item {item.id}"
                )

            items.append(
                SaleDetailItemResponse(
                    id=item.id,  # type: ignore
                    product_presentation_id=presentation.id,  # type: ignore
                    product_id=product.id,  # type: ignore
                    product_name=product.name,
                    presentation_name=presentation.name,
                    quantity=item.quantity,
                    conversion_factor=item.conversion_factor,
                    total_base_units=item.total_base_units,
                    unit_price_without_tax=item.unit_price_without_tax,
                    tax_rate=item.tax_rate,
                    unit_tax_amount=item.unit_tax_amount,
                    unit_price_with_tax=item.unit_price_with_tax,
                    subtotal_without_tax=item.subtotal_without_tax,
                    tax_amount=item.tax_amount,
                    subtotal=item.subtotal,
                )
            )

            if item.tax_rate == Decimal("0"):
                subtotal_0 += item.subtotal_without_tax
            elif item.tax_rate == Decimal("15"):
                subtotal_15 += item.subtotal_without_tax
                tax_15 += item.tax_amount
            else:
                # si luego manejas otros impuestos, aquí puedes extenderlo
                subtotal_15 += item.subtotal_without_tax
                tax_15 += item.tax_amount

        summary = SaleSummaryResponse(
            subtotal_0=subtotal_0,
            subtotal_15=subtotal_15,
            tax_15=tax_15,
            total=sale.total_amount,
        )

        return SaleResponse(
            id=sale.id,  # type: ignore
            sale_date=sale.sale_date,
            total_amount=sale.total_amount,
            payment_method=sale.payment_method.value if hasattr(sale.payment_method, "value") else str(sale.payment_method),
            sale_items=items,
            summary=summary,
        )

    
    #Obtiene todas las ven  tas con sus items
    def get_all_sales(self,search_params: SaleSearch, sucursal_id: Optional[int] = None) -> List[SaleResume]:
        date_from = search_params.date_from or date.today().strftime("%Y-%m-%d")
        date_to = search_params.date_to or date.today().strftime("%Y-%m-%d")
        rows=self.repository.get_all(
        sucursal_id=sucursal_id,
        date_from=date_from,date_to=date_to,
        skip=search_params.skip,
        limit=search_params.limit)
        result: list[SaleResume] = []
        for sale in rows:
            result.append(SaleResume(
                id=sale.id,
                sale_date=sale.sale_date,
                total_amount=sale.total_amount,
                payment_method=sale.payment_method,
                items_count=sale.items_count
            ))
        return result
    #Actualiza una venta y sus items
    def update_sale(self, sale_id: int, sale_data: SaleUpdate) -> SaleResponse:
        sale = self.repository.get(sale_id)
        if not sale:
            raise ValueError("Venta no encontrada")
        try:
            if sale_data.user_sucursal_id is not None:
                sale.user_sucursal_id = sale_data.user_sucursal_id
            if sale_data.sale_items is not None:
                # Eliminar items existentes
                if sale.sale_items:
                    self.repository.delete_sale_items(sale)
                # Agregar nuevos items
                for item_data in sale_data.sale_items:
                    product_presentation = self.product_presentation_repo.get(item_data.product_presentation_id)
                    quantity = item_data.quantity * product_presentation.unit_quantity
                    sale_item = SaleItem(
                        product_presentation_id=item_data.product_presentation_id,
                        quantity=quantity,
                        unit_price=product_presentation.sale_price
                    )
                    sale.total_amount += sale_item.quantity * sale_item.unit_price
                    sale.sale_items.append(sale_item)
            updated_sale = self.repository.update(sale)
            return SaleResponse.model_validate(updated_sale)
        except Exception as e:
            raise ValueError(f"Error al actualizar la venta: {e}")
    #Elimina una venta y sus items (por cascada)
    def delete_sale(self, sale_id: int) -> None:
        sale = self.repository.get(sale_id)
        if not sale:
            raise ValueError("Venta no encontrada")
        self.repository.delete(sale)
