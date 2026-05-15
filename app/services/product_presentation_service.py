from typing import Optional
import math

from sqlmodel import Session

from app.models.product import Product
from app.models.product_presentation import ProductPresentation
from app.models.user import User
from app.repositories.product_presentation_repository import ProductPresentationRepository
from app.repositories.product_repository import ProductRepository
from app.repositories.user_sucursal_repository import UserSucursalRepository
from app.repositories.inventory_bucket_repository import InventoryBucketRepository
from app.schemas.product_presentation import (
    ProductPresentationCreate,
    ProductPresentationEnabled,
    ProductPresentationUpdate,
    ProductPresentationOption,
    ProductPresentationPurchaseOption,
    ProductPresentationPurchaseOptionListResponse,
    ProductPresentationSaleOptionListResponse,
    ProductPresentationSaleOption,
    ProductPresentationBarcodeResponse
)


class ProductPresentationService:
    """
    Servicio de negocio para la gestión de presentaciones de producto.
    """

    def __init__(self, db: Session):
        self.repository = ProductPresentationRepository(db)
        self.pro_repo = ProductRepository(db)
        self.us_repo = UserSucursalRepository(db)
        self.inventory_bucket_repository = InventoryBucketRepository(db)

    def _validate_barcode_consistency(
        self,
        barcode: Optional[str],
        barcode_type,
    ) -> None:
        """
        Valida consistencia entre barcode y barcode_type.
        """
        if barcode and not barcode_type:
            raise ValueError(
                "Si se registra un código de barras, también debe indicarse el tipo de código"
            )

        if barcode_type and not barcode:
            raise ValueError(
                "No se puede indicar el tipo de código de barras sin registrar el código"
            )

    def _validate_default_flags(
        self,
        use_for_sale: bool,
        use_for_purchase: bool,
        is_default_for_sale: bool,
        is_default_for_purchase: bool,
    ) -> None:
        """
        Valida coherencia entre flags de uso y flags predeterminados.
        """
        if is_default_for_sale and not use_for_sale:
            raise ValueError(
                "Una presentación predeterminada para venta debe estar habilitada para venta"
            )

        if is_default_for_purchase and not use_for_purchase:
            raise ValueError(
                "Una presentación predeterminada para compra debe estar habilitada para compra"
            )

    def create_presentation(self, data: ProductPresentationCreate) -> ProductPresentation:
        """
        Crea una nueva presentación aplicando reglas de negocio.
        """
        product = self.repository.db.get(Product, data.product_id)
        if not product:
            raise ValueError(f"El producto con id {data.product_id} no existe")

        existing_presentation = self.repository.get_by_name_and_product(
            data.name,
            data.product_id
        )
        if existing_presentation:
            raise ValueError(
                f"Ya existe una presentación con el nombre '{data.name}' para el producto con id {data.product_id}"
            )

        self._validate_barcode_consistency(data.barcode, data.barcode_type)
        self._validate_default_flags(
            use_for_sale=data.use_for_sale,
            use_for_purchase=data.use_for_purchase,
            is_default_for_sale=data.is_default_for_sale,
            is_default_for_purchase=data.is_default_for_purchase,
        )

        if data.barcode:
            existing_barcode = self.repository.get_by_barcode(data.barcode)
            if existing_barcode:
                raise ValueError("El código de barras ya está registrado en otra presentación")

        if data.use_for_sale and not product.is_sellable:
            raise ValueError(
                "No se puede crear una presentación para venta porque el producto no es vendible"
            )

        presentation = self.repository.create(data)

        if presentation.is_default_for_sale:
            self.repository.clear_default_for_sale(
                product_id=presentation.product_id,
                exclude_id=presentation.id
            )

        if presentation.is_default_for_purchase:
            self.repository.clear_default_for_purchase(
                product_id=presentation.product_id,
                exclude_id=presentation.id
            )

        return self.repository.get(presentation.id) # type: ignore

    def get_presentation(self, presentation_id: int) -> Optional[ProductPresentation]:
        return self.repository.get(presentation_id)

    def list_all_presentations(self) -> list[ProductPresentation]:
        return self.repository.list_all()

    def list_active_presentations(self) -> list[ProductPresentationEnabled]:
        presentations = self.repository.list_active()

        return [
            ProductPresentationEnabled(
                presentation_id=p.id, # type: ignore
                product_name=p.product.name, # type: ignore
                presentation_name=p.name,
                conversion_factor=p.conversion_factor,
                sale_price=p.sale_price,
                use_for_sale=p.use_for_sale,
                use_for_purchase=p.use_for_purchase,
            )
            for p in presentations
        ]

    def get_product_presentation_options(self, product_id: int) -> list[ProductPresentationOption]:
        product = self.pro_repo.get(product_id)
        if not product:
            raise ValueError("El producto no existe")

        presentations = self.repository.get_active_by_product_id(product_id)

        return [
            ProductPresentationOption.model_validate(p, from_attributes=True)
            for p in presentations
        ]
    
    def update_presentation(
        self,
        presentation_id: int,
        data: ProductPresentationUpdate
    ) -> Optional[ProductPresentation]:
        """
        Actualiza una presentación existente aplicando reglas de negocio.
        """
        existing = self.repository.get(presentation_id)
        if not existing:
            raise ValueError(f"La presentación con id {presentation_id} no existe")

        final_name = data.name if data.name is not None else existing.name

        update_data = data.model_dump(exclude_unset=True)

        final_barcode = update_data["barcode"] if "barcode" in update_data else existing.barcode
        final_barcode_type = (
            update_data["barcode_type"] if "barcode_type" in update_data else existing.barcode_type
        )
        final_use_for_sale = (
            update_data["use_for_sale"] if "use_for_sale" in update_data else existing.use_for_sale
        )
        final_use_for_purchase = (
            update_data["use_for_purchase"] if "use_for_purchase" in update_data else existing.use_for_purchase
        )
        final_default_for_sale = (
            update_data["is_default_for_sale"]
            if "is_default_for_sale" in update_data
            else existing.is_default_for_sale
        )
        final_default_for_purchase = (
            update_data["is_default_for_purchase"]
            if "is_default_for_purchase" in update_data
            else existing.is_default_for_purchase
        )

        existing_presentation = self.repository.get_by_name_and_product(
            final_name,
            existing.product_id
        )
        if existing_presentation and existing_presentation.id != presentation_id:
            raise ValueError(
                f"Ya existe una presentación con el nombre '{final_name}' para el producto con id {existing.product_id}"
            )

        self._validate_barcode_consistency(final_barcode, final_barcode_type)
        self._validate_default_flags(
            use_for_sale=final_use_for_sale,
            use_for_purchase=final_use_for_purchase,
            is_default_for_sale=final_default_for_sale,
            is_default_for_purchase=final_default_for_purchase,
        )

        if final_barcode:
            barcode_owner = self.repository.get_by_barcode(final_barcode)
            if barcode_owner and barcode_owner.id != presentation_id:
                raise ValueError("El código de barras ya está registrado en otra presentación")

        product = existing.product
        if final_use_for_sale and not product.is_sellable: # type: ignore
            raise ValueError(
                "No se puede marcar esta presentación para venta porque el producto no es vendible"
            )

        updated = self.repository.update(presentation_id, data)
        if not updated:
            return None

        if updated.is_default_for_sale:
            self.repository.clear_default_for_sale(
                product_id=updated.product_id,
                exclude_id=updated.id
            )

        if updated.is_default_for_purchase:
            self.repository.clear_default_for_purchase(
                product_id=updated.product_id,
                exclude_id=updated.id
            )

        return self.repository.get(updated.id) # type: ignore

    def delete_presentation(self, presentation_id: int) -> bool:
        return self.repository.delete(presentation_id)

    def toggle_presentation_status(self, presentation_id: int) -> bool:
        presentation = self.repository.get(presentation_id)
        if not presentation:
            raise ValueError(f"La presentación con id {presentation_id} no existe")
        return self.repository.toggle_status(presentation)
    


    def list_purchase_options(
        self,
        only_purchased_products: bool = True,
        search: str | None = None,
        page: int = 1,
        page_size: int = 10
    ) -> ProductPresentationPurchaseOptionListResponse:
        rows, total = self.repository.list_purchase_options(
            only_purchased_products=only_purchased_products,
            search=search,
            page=page,
            page_size=page_size
        )
    
        items = [
            ProductPresentationPurchaseOption(
                id=presentation.id,  # type: ignore
                label=f"{product.name} | {presentation.name} | factor: {presentation.conversion_factor}",
                product_id=product.id,  # type: ignore
                product_name=product.name,
                presentation_name=presentation.name,
                conversion_factor=presentation.conversion_factor,
                is_default_for_purchase=presentation.is_default_for_purchase,
                tax_rate=presentation.tax_rate,
            )
            for presentation, product in rows
        ]
    
        total_pages = math.ceil(total / page_size) if total > 0 else 1
    
        return ProductPresentationPurchaseOptionListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages
        )
        
    def list_sale_options(
        self,
        current_user: User,
        sucursal_id: int,
        only_sellable_products: bool = True,
        search: str | None = None,
        page: int = 1,
        page_size: int = 10
    ) -> ProductPresentationSaleOptionListResponse:
        sale_bucket = self.inventory_bucket_repository.get_by_code_and_sucursal(
            code="SALE",
            sucursal_id=sucursal_id
        )

        if not sale_bucket:
            raise ValueError("No existe bucket de venta configurado")
        user_sucursal = self.us_repo.get_active(
            user_id=current_user.id,  # type: ignore
            sucursal_id=sucursal_id,
        )
    
        if not user_sucursal:
            raise ValueError("No autorizado para esta sucursal")
    
        rows, total = self.repository.list_sale_options(
            sucursal_id=sucursal_id,
            inventory_bucket_id=sale_bucket.id, # type: ignore
            only_sellable_products=only_sellable_products,
            search=search,
            page=page,
            page_size=page_size
        )
    
        items = []
    
        for presentation, product, product_stock in rows:
            stock_base = float(product_stock.quantity_base) if product_stock else 0.0
            stock_available = (
                stock_base / presentation.conversion_factor
                if presentation.conversion_factor > 0
                else 0.0
            )
            can_sell = stock_base >= presentation.conversion_factor
    
            items.append(
                ProductPresentationSaleOption(
                    id=presentation.id,  # type: ignore
                    label=(
                        f"{product.name} | {presentation.name} | "
                        f"${float(presentation.sale_price):.2f} | stock: {stock_available:.2f}"
                    ),
                    product_id=product.id,  # type: ignore
                    product_name=product.name,
                    presentation_name=presentation.name,
                    conversion_factor=presentation.conversion_factor,
                    sale_price=float(presentation.sale_price),  # type: ignore
                    is_default_for_sale=presentation.is_default_for_sale,
                    tax_rate=presentation.tax_rate,
                    barcode=presentation.barcode,
                    stock_base=stock_base,
                    stock_available=stock_available,
                    can_sell=can_sell,
                )
            )
    
        total_pages = math.ceil(total / page_size) if total > 0 else 1
    
        return ProductPresentationSaleOptionListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages
        )
        
    def get_by_barcode(self, barcode: str):
        presentation = self.repository.get_by_barcode(barcode)
        
        if not presentation:
            raise ValueError("No existe una presentación con ese código")
        
        return ProductPresentationBarcodeResponse(
            presentation_id = presentation.id,
            presentation_name=presentation.name,
            barcode=presentation.barcode,
            conversion_factor=presentation.conversion_factor,
            
            product_id=presentation.product_id,
            product_name=presentation.product.name,
            base_unit=presentation.product.base_unit
            
        )