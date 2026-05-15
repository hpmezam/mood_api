from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from sqlmodel import Session

from app.models.purchase import Purchase
from app.models.purchase_item import PurchaseItem
from app.models.user import User
from app.schemas.purchase import (
    PurchaseCreate,
    PurchaseStatus,
    PurchaseListItem,
    PurchaseSearch,
)
from app.repositories.purchase_repository import PurchaseRepository
from app.repositories.supplier_repository import SupplierRepository
from app.repositories.sucursal_repository import SucursalRepository
from app.repositories.user_sucursal_repository import UserSucursalRepository
from app.repositories.product_presentation_repository import ProductPresentationRepository
from app.repositories.supplier_product_presentation_repository import SupplierProductPresentationRepository
from app.repositories.inventory_bucket_repository import InventoryBucketRepository
from app.services.stock_movement_service import StockMovementService

MONEY = Decimal("0.01")
QTY = Decimal("0.001")
COST = Decimal("0.000001")

class PurchaseService:
    def __init__(self, db: Session):
        self.db = db
        self.pur_repo = PurchaseRepository(db)
        self.sup_repo = SupplierRepository(db)
        self.s_repo = SucursalRepository(db)
        self.us_repo = UserSucursalRepository(db)
        self.pp_repo = ProductPresentationRepository(db)
        self.spp_repo = SupplierProductPresentationRepository(db)
        self.bucket_repo = InventoryBucketRepository(db)
      
    def _validate_bucket_for_sucursal(self, inventory_bucket_id: int, sucursal_id: int):
        bucket = self.bucket_repo.get(inventory_bucket_id)
        if not bucket:
            raise ValueError(f"Bucket de inventario {inventory_bucket_id} no encontrado")

        if bucket.sucursal_id != sucursal_id:
            raise ValueError("El bucket no pertenece a la sucursal de la compra")

        if not bucket.is_active:
            raise ValueError("El bucket seleccionado está inactivo")

        return bucket
             
    def create_purchase(
        self,
        purchase_data: PurchaseCreate,
        current_user: User,
        sucursal_id: int
    ) -> Purchase:
        try:
            supplier = self.sup_repo.get(purchase_data.supplier_id)
            if not supplier:
                raise ValueError("Proveedor no existe")
            
            if hasattr(supplier, "is_active") and not supplier.is_active:
                raise ValueError("Proveedor inactivo")
    
            branch = self.s_repo.get(sucursal_id)
            if not branch:
                raise ValueError("Sucursal no existe")
            
            if hasattr(branch, "is_active") and not branch.is_active:
                raise ValueError("Sucursal inactiva")
    
            user_sucursal = self.us_repo.get_active(
                user_id=current_user.id,  # type: ignore
                sucursal_id=sucursal_id,
            )
            if not user_sucursal:
                raise ValueError("No tienes acceso a esta sucursal")
    
            if not purchase_data.purchase_items:
                raise ValueError("La compra debe tener al menos un ítem")
    
            purchase = Purchase(
                supplier_id=purchase_data.supplier_id,
                sucursal_id=sucursal_id,
                purchase_date=purchase_data.purchase_date, # type: ignore
                invoice_number=purchase_data.invoice_number,
                authorization_code=purchase_data.authorization_code,
                subtotal_0=Decimal("0.00"),
                subtotal_taxable=Decimal("0.00"),
                subtotal=Decimal("0.00"),
                tax_total=Decimal("0.00"),
                total_amount=Decimal("0.00"),
                status=PurchaseStatus.DRAFT,
                payment_method=purchase_data.payment_method,
                created_by=user_sucursal.id, # type: ignore
            )
    
            self.pur_repo.add(purchase)
            self.db.flush()
    
            if purchase.id is None:
                raise ValueError("No se pudo generar el ID de la compra")
    
            subtotal_0 = Decimal("0.00")
            subtotal_taxable = Decimal("0.00")
            tax_total = Decimal("0.00")
            total_amount = Decimal("0.00")
    
            for item in purchase_data.purchase_items:
                
                # =========================
                # CANTIDADES
                # =========================
                self._validate_bucket_for_sucursal(
                    inventory_bucket_id=item.inventory_bucket_id,
                    sucursal_id=sucursal_id
                )
                
                packages_qty = Decimal(str(item.packages_qty or 0)).quantize(
                    QTY, rounding=ROUND_HALF_UP
                )
                units_qty = Decimal(str(item.units_qty or 0)).quantize(
                    QTY, rounding=ROUND_HALF_UP
                )
    
                if packages_qty <= 0 and units_qty <= 0:
                    raise ValueError("Cada ítem debe tener packages_qty o units_qty mayor a 0")
    
                if item.supplier_product_presentation_id is None:
                    raise ValueError("Cada ítem debe enviar supplier_product_presentation_id")
    
                spp = self.spp_repo.get(item.supplier_product_presentation_id)
                if not spp:
                    raise ValueError(
                        f"Asociación proveedor-presentación {item.supplier_product_presentation_id} no encontrada"
                    )
    
                if not spp.is_active:
                    raise ValueError(
                        f"La asociación proveedor-presentación {spp.id} está inactiva"
                    )
    
                if spp.supplier_id != purchase_data.supplier_id:
                    raise ValueError(
                        "La asociación proveedor-presentación no pertenece al proveedor seleccionado"
                    )
    
                tax_rate = Decimal(str(spp.tax_rate)).quantize(
                    Decimal("0.0001"), rounding=ROUND_HALF_UP
                )

                # =========================
                # CONVERSIÓN DE UNIDADES
                # =========================
                conversion_factor = Decimal("0")
    
                if spp.is_mixed:
                    if item.product_presentation_id is not None:
                        raise ValueError(
                            "Un ítem mixto no debe enviar product_presentation_id"
                        )
                        
                    if spp.is_mixed and units_qty > 0:
                        raise ValueError(
                            "Los ítems mixtos no permiten unidades; use solo cajas completas"
                        )
    
                    if not spp.components:
                        raise ValueError(
                            f"La asociación mixta {spp.id} no tiene componentes"
                        )
    
                    total_component_units = Decimal("0")
    
                    for comp in spp.components:
                        if not comp.product_presentation:
                            raise ValueError(
                                f"El componente {comp.id} no tiene product_presentation"
                            )
    
                        if not comp.product_presentation.is_active:
                            raise ValueError(
                                f"La presentación componente {comp.product_presentation_id} está inactiva"
                            )
    
                        # IMPORTANTE:
                        # En mixtos de botellas surtidas, component_quantity representa
                        # unidades base dentro del mix, NO paquetes/presentaciones completas.
                        comp_units = Decimal(str(comp.component_quantity)).quantize(
                            QTY, rounding=ROUND_HALF_UP
                        )
    
                        if comp_units <= 0:
                            raise ValueError(
                                f"El componente {comp.id} tiene una cantidad inválida"
                            )
    
                        total_component_units += comp_units
    
                    total_component_units = total_component_units.quantize(
                        QTY, rounding=ROUND_HALF_UP
                    )
    
                    if total_component_units <= 0:
                        raise ValueError(
                            f"La asociación mixta {spp.id} tiene un factor total inválido"
                        )
    
                    # Para el mix:
                    # 1 package = 1 caja mixta completa
                    # units_qty = unidades base adicionales del mismo mix
                    conversion_factor = total_component_units
    
                    total_base_units = (
                        packages_qty * conversion_factor + units_qty  #PILAS AQUI CON units_qty
                    ).quantize(QTY, rounding=ROUND_HALF_UP)
    
                    quantity = (total_base_units / conversion_factor).quantize(
                        QTY, rounding=ROUND_HALF_UP
                    )
    
                else:
                    if item.product_presentation_id is None:
                        raise ValueError(
                            "Un ítem normal debe enviar product_presentation_id"
                        )
    
                    if spp.product_presentation_id != item.product_presentation_id:
                        raise ValueError(
                            "La asociación proveedor-presentación no coincide con la presentación enviada"
                        )
    
                    presentation = self.pp_repo.get(item.product_presentation_id)
                    if not presentation:
                        raise ValueError(
                            f"Presentación con ID {item.product_presentation_id} no encontrada"
                        )
    
                    if not presentation.is_active:
                        raise ValueError(
                            f"La presentación {item.product_presentation_id} está inactiva"
                        )
    
                    conversion_factor = Decimal(str(presentation.conversion_factor)).quantize(
                        QTY, rounding=ROUND_HALF_UP
                    )
    
                    if conversion_factor <= 0:
                        raise ValueError(
                            f"La presentación {item.product_presentation_id} tiene un factor de conversión inválido"
                        )
    
                    total_base_units = (
                        packages_qty * conversion_factor + units_qty
                    ).quantize(QTY, rounding=ROUND_HALF_UP)
    
                    quantity = (total_base_units / conversion_factor).quantize(
                        QTY, rounding=ROUND_HALF_UP
                    )

                # =========================
                # COSTOS
                # =========================  
                provided_unit_cost = item.unit_cost_without_tax 
                provided_total = getattr(item, "line_total", None)
                 
                tax_multiplier = (tax_rate / Decimal("100")).quantize(
                    Decimal("0.000001"),
                    rounding=ROUND_HALF_UP
                )
                
                # Caso 1: Viene costo unitario
                if provided_unit_cost is not None:
                    unit_cost_without_tax = Decimal(str(provided_unit_cost)).quantize(
                        COST, rounding=ROUND_HALF_UP
                    )
                    
                    line_subtotal_without_tax = (quantity * unit_cost_without_tax).quantize(
                        MONEY, rounding=ROUND_HALF_UP
                    )
                    
                # Caso 2: Viene total (factura proveedor / nota simple)
                elif provided_total is not None:
                    total = Decimal(str(provided_total)).quantize(
                        MONEY, rounding=ROUND_HALF_UP
                    )
                    
                    # Reconstruir subtotal sin IVA
                    if tax_rate > 0:
                        line_subtotal_without_tax = (
                            total / (Decimal("1") + tax_multiplier)
                        ).quantize(MONEY, rounding=ROUND_HALF_UP)
                    else:
                        line_subtotal_without_tax = total
                    
                    # Reconstruir consto unitario
                    unit_cost_without_tax = (
                        line_subtotal_without_tax / quantity
                    ).quantize(COST, rounding=ROUND_HALF_UP)
                else:
                    raise ValueError(
                        "Debe enviar unit_cost_without_tax o line_total"
                    )
                # =========================
                # DERIVADOS
                # =========================
                unit_tax_amount = (unit_cost_without_tax * tax_multiplier).quantize(
                    COST, rounding=ROUND_HALF_UP
                )
    
                unit_cost_with_tax = (unit_cost_without_tax + unit_tax_amount).quantize(
                    COST, rounding=ROUND_HALF_UP
                )

                # =========================
                # DESCUENTO
                # =========================
                discount_rate = Decimal(str(item.discount_rate or 0)).quantize(
                    Decimal("0.0001"), rounding=ROUND_HALF_UP
                )

                discount_amount = Decimal(str(item.discount_amount or 0)).quantize(
                    MONEY, rounding=ROUND_HALF_UP
                )
                
                # =========================
                # NORMALIZACIÓN
                # =========================
                if discount_rate > 0 and discount_amount > 0:
                    discount_amount = Decimal("0.00")
                    
                # calcular descuento total aplicado
                if discount_amount > 0:
                    applied_discount = discount_amount
                elif discount_rate > 0:
                    applied_discount = (line_subtotal_without_tax * (discount_rate / Decimal("100"))).quantize(
                        MONEY, rounding=ROUND_HALF_UP
                    )
                else:
                    applied_discount = Decimal("0.00")

                subtotal_after_discount = (line_subtotal_without_tax - applied_discount).quantize(
                    MONEY, rounding=ROUND_HALF_UP
                )
                
                if subtotal_after_discount < 0:
                    raise ValueError("El descuento no puede ser mayor al subtotal")
                
                line_tax_amount = (subtotal_after_discount * tax_multiplier).quantize(
                    MONEY, rounding=ROUND_HALF_UP
                )
    
                line_total = (subtotal_after_discount + line_tax_amount).quantize(
                    MONEY, rounding=ROUND_HALF_UP
                )

                # =========================
                # PERSISTENCIA
                # =========================   
                purchase_item = PurchaseItem(
                    purchase_id=purchase.id,
                    supplier_product_presentation_id=item.supplier_product_presentation_id,
                    product_presentation_id=item.product_presentation_id,
                    inventory_bucket_id=item.inventory_bucket_id,
                    
                    packages_qty=packages_qty,
                    units_qty=units_qty,
                    quantity=quantity,
                    conversion_factor=conversion_factor,
                    total_base_units=total_base_units,
                    
                    supplier_product_code=spp.supplier_product_code,
                    supplier_product_name=spp.supplier_product_name,
                    
                    unit_cost_without_tax=unit_cost_without_tax,
                    
                    discount_rate=discount_rate,
                    discount_amount=applied_discount,
                    
                    tax_rate=tax_rate,
                    unit_tax_amount=unit_tax_amount,
                    unit_cost_with_tax=unit_cost_with_tax,
                    
                    subtotal_without_tax=line_subtotal_without_tax,
                    subtotal_after_discount=subtotal_after_discount,
                    tax_amount=line_tax_amount,
                    line_total=line_total,
                )
                self.db.add(purchase_item)
                
                # =========================
                # TOTALES
                # =========================   
                total_amount += line_total
                if tax_rate == Decimal("0"):
                    subtotal_0 += subtotal_after_discount
                else:
                    subtotal_taxable += subtotal_after_discount
                tax_total += line_tax_amount

            purchase.subtotal_0 = subtotal_0.quantize(MONEY, rounding=ROUND_HALF_UP)
            purchase.subtotal_taxable = subtotal_taxable.quantize(MONEY, rounding=ROUND_HALF_UP)
            purchase.subtotal = (subtotal_0 + subtotal_taxable).quantize(MONEY, rounding=ROUND_HALF_UP)
            purchase.tax_total = tax_total.quantize(MONEY, rounding=ROUND_HALF_UP)
            purchase.total_amount = total_amount.quantize(MONEY, rounding=ROUND_HALF_UP)
    
            self.db.add(purchase)
            self.db.commit()
    
            created = self.pur_repo.get(purchase.id)
            if not created:
                raise ValueError("Compra creada pero no se pudo recuperar")
    
            return created
    
        except Exception as e:
            self.db.rollback()
            raise ValueError(f"Error al crear la compra: {e}")
        
    def receive_purchase(self, purchase_id: int, current_user: User):
        try:
            purchase = self.pur_repo.get(purchase_id)
            
            if not purchase:
                raise ValueError(f"La compra con ID {purchase_id} no existe")

            if purchase.status != PurchaseStatus.DRAFT:
                raise ValueError("Solo se pueden recibir compras en estado DRAFT")

            user_sucursal = self.us_repo.get_active(
                user_id=current_user.id,  # type: ignore
                sucursal_id=purchase.sucursal_id,
            )
            
            if not user_sucursal:
                raise ValueError("No autorizado para esta sucursal")

            if not purchase.purchase_items:
                raise ValueError("La compra no tiene ítems")

            stock_service = StockMovementService(self.db)

            for item in purchase.purchase_items:
                
                self._validate_bucket_for_sucursal(
                    inventory_bucket_id=item.inventory_bucket_id,
                    sucursal_id=purchase.sucursal_id
                )
                
                spp = item.supplier_product_presentation
                
                if not spp:
                    raise ValueError(
                        f"No se pudo resolver la asociación proveedor-presentación del item {item.id}"
                    )
                
                unit_cost_base = Decimal("0")
                
                if item.total_base_units and Decimal(str(item.total_base_units)) > 0:
                    unit_cost_base = (
                        Decimal(str(item.subtotal_without_tax))
                        / Decimal(str(item.total_base_units))
                    ).quantize(QTY, rounding=ROUND_HALF_UP)
                    
                total_cost = Decimal(str(item.subtotal_without_tax)).quantize(
                    QTY, rounding=ROUND_HALF_UP
                )   
                
                # Caso mixto: no tiene product_presentation_id, pero sí componentes con sus presentaciones
                if spp.is_mixed:
                    if item.units_qty and item.units_qty > 0:
                        raise ValueError(
                            f"El ítem {item.id} es mixto y no debe tener units_qty mayor a 0"
                        )
                        
                    if not spp.components:
                        raise ValueError(
                            f"La asociación mixta {spp.id} no tiene componentes"
                        )
                        
                    for comp in spp.components:
                        if not comp.product_presentation:
                            raise ValueError(
                                f"El componente {comp.id} no tiene product_presentation"
                            )
                            
                        if not comp.product_presentation.product_id:
                            raise ValueError(
                                f"No se pudo resolver el producto interno del componente {comp.id} del item {item.id}"
                            )
                            
                        quantity_base = (
                            Decimal(str(item.packages_qty)) * Decimal(str(comp.component_quantity))
                        ).quantize(QTY, rounding=ROUND_HALF_UP)
                        
                        if quantity_base <= 0:
                            continue
                        
                        component_total_cost = (
                            unit_cost_base * quantity_base
                        ).quantize(QTY, rounding=ROUND_HALF_UP)
                        
                        stock_service.register_product_purchase(
                            sucursal_id=purchase.sucursal_id,
                            product_id=comp.product_presentation.product_id,
                            inventory_bucket_id=item.inventory_bucket_id,
                            quantity_base=quantity_base,
                            unit_cost_base=unit_cost_base,
                            total_cost=component_total_cost,
                            user_id=current_user.id,  # type: ignore
                            purchase_id=purchase.id,
                        )
                
                # Caso normal: tiene product_presentation_id directo        
                else:        
                    if not item.product_presentation or not item.product_presentation.product_id:
                        raise ValueError(
                            f"No se pudo resolver el producto interno del item {item.id}"
                        )

                    quantity_base = Decimal(
                        str(item.total_base_units)
                    ).quantize(QTY, rounding=ROUND_HALF_UP)
                    
                    stock_service.register_product_purchase(
                        sucursal_id=purchase.sucursal_id,
                        product_id=item.product_presentation.product_id,
                        inventory_bucket_id=item.inventory_bucket_id,
                        quantity_base=quantity_base,
                        unit_cost_base=unit_cost_base,
                        total_cost=total_cost,
                        user_id=current_user.id,  # type: ignore
                        purchase_id=purchase.id,
                    )

            purchase.status = PurchaseStatus.RECEIVED
            self.db.add(purchase)
            self.db.commit()

            updated = self.pur_repo.get(purchase.id) # type: ignore
            if not updated:
                raise ValueError("Compra recibida pero no se pudo recuperar")

            return updated

        except Exception as e:
            self.db.rollback()
            raise ValueError(f"Error al recibir la compra: {e}")
        
    def cancel_purchase(self, purchase_id: int, current_user: User) -> Purchase:
        try:
            purchase = self.pur_repo.get(purchase_id)
            if not purchase:
                raise ValueError("Compra no encontrada")

            if purchase.status != PurchaseStatus.DRAFT:
                raise ValueError("Solo se pueden cancelar compras en estado DRAFT")

            purchase.status = PurchaseStatus.CANCELLED
            self.db.add(purchase)
            self.db.commit()

            updated = self.pur_repo.get(purchase.id) # type: ignore
            if not updated:
                raise ValueError("Compra cancelada pero no se pudo recuperar")

            return updated

        except Exception as e:
            self.db.rollback()
            raise ValueError(f"Error al cancelar la compra: {e}")
        
        # for item_data in data.purchase_items:

        #     #  DETERMINAR TIPO + PRECIO
        #     product = self.product_repository.get(item_data.product_id)
        #     if not product:
        #         raise ValueError("Producto no existe")
        #     unit_price = product.sale_price  # o sale_price, según negocio
        #     print("Reference ID in register_product_purchase:", purchase.id)
        #     StockMovementService(self.session).register_product_purchase(
        #         sucursal_id=purchase.sucursal_id,
        #         product_id=product.id,
        #         quantity=item_data.quantity,
        #         created_by=current_user.id,
        #         reference_id=purchase.id
        #     )

        #     total_price = item_data.quantity * unit_price

        #     purchase_item = PurchaseItem(
        #         product_id=item_data.product_id,
        #         quantity=item_data.quantity,
        #         total_price=total_price,
        #     )
        #     print(f"purchase_item: {purchase_item}")
        #     #calcular total_amount
        #     purchase.total_amount += total_price
        #     purchase.purchase_items.append(purchase_item)
        # return self.repository.create(purchase)

    def get_purchase(self, purchase_id: int) -> Optional[Purchase]:
            return self.pur_repo.get(purchase_id)
        
    def list_all_purchases(self) -> list[Purchase]:
            return self.pur_repo.list_all()
        
    def update_purchase(self, purchase_id: int, data: PurchaseCreate) -> Optional[Purchase]:
            purchase = self.pur_repo.get(purchase_id)
            if not purchase:
                return None
            
            purchase.supplier_id = data.supplier_id
            purchase.sucursal_id = data.sucursal_id # type: ignore
            purchase.status = data.status # type: ignore
            
            # Actualizar ítems de compra (esto es simplificado; en un caso real, se necesitaría lógica más compleja)
            purchase.purchase_items.clear()
            for item_data in data.purchase_items:
                purchase_item = PurchaseItem(
                    product_id=item_data.product_id, # type: ignore
                    quantity=item_data.quantity, # type: ignore
                    inventory_bucket_id=item_data.inventory_bucket_id
                ) 
                purchase.purchase_items.append(purchase_item)
            updated_purchase = self.pur_repo.update(purchase)
            return updated_purchase
        
    def list_purchases_compact(self, sucursal_id: int | None = None) -> list[PurchaseListItem]:
        rows = self.pur_repo.list_compact(sucursal_id=sucursal_id)
    
        result: list[PurchaseListItem] = []
        for purchase, items_count in rows:
            result.append(
                PurchaseListItem(
                    id=purchase.id,  # type: ignore
                    purchase_date=purchase.purchase_date,  # type: ignore
                    status=purchase.status,  # type: ignore
                    total_amount=purchase.total_amount,  # type: ignore
                    items_count=int(items_count or 0),
                    supplier=purchase.supplier,  # type: ignore
                    sucursal=purchase.sucursal,  # type: ignore
                    created_user=(
                        purchase.created_by_user_sucursal.user
                        if purchase.created_by_user_sucursal and purchase.created_by_user_sucursal.user
                        else None
                    ),  # type: ignore
                )
            )
    
        return result
    
    def search_purchases(
        self,
        purchase_params: PurchaseSearch,
        sucursal_id: Optional[int] = None
    ) -> list[PurchaseListItem]:
        date_from = purchase_params.date_from or date.today().strftime("%Y-%m-%d")
        date_to = purchase_params.date_to or date.today().strftime("%Y-%m-%d")

        rows = self.pur_repo.search(
            date_from=date_from,
            date_to=date_to,
            sucursal_id=sucursal_id,
            skip=purchase_params.skip,
            limit=purchase_params.limit,
            status=purchase_params.status,
        )

        result: list[PurchaseListItem] = []
        for purchase, items_count in rows:
            result.append(
                PurchaseListItem(
                    id=purchase.id,  # type: ignore
                    purchase_date=purchase.purchase_date,  # type: ignore
                    status=purchase.status,  # type: ignore
                    total_amount=purchase.total_amount,  # type: ignore
                    supplier=purchase.supplier,  # type: ignore
                    items_count=int(items_count or 0),
                    sucursal=purchase.sucursal,  # type: ignore
                    created_user=(
                        purchase.created_by_user_sucursal.user
                        if purchase.created_by_user_sucursal and purchase.created_by_user_sucursal.user
                        else None
                    )  # type: ignore
                )
            )

        return result