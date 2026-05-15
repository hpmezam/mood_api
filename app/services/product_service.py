from typing import Optional

from sqlmodel import Session
from fastapi import HTTPException, status

from app.models.product import Product, ProductType
from app.repositories.product_presentation_repository import ProductPresentationRepository
from app.repositories.inventory_bucket_repository import InventoryBucketRepository
from app.repositories.product_repository import ProductRepository
from app.schemas.product import (
    ProductCreate,
    ProductRead,
    ProductSummary,
    ProductUpdate,
    ProductOption
)
from app.schemas.product_presentation import (
    ProductPresentationSummary,
    ProductPresentationsByProduct,
)
from app.services.stock_movement_service import StockMovementService


class ProductService:
    """
    Servicio de negocio para la gestión de productos.

    Centraliza las validaciones, reglas de negocio y coordinación
    entre repositorios y otros servicios relacionados.
    """

    def __init__(self, db: Session):
        self.repository = ProductRepository(db)
        self.product_presentation_repository = ProductPresentationRepository(db)
        self.stock_service = StockMovementService(db)
        self.inventory_bucket_repository = InventoryBucketRepository(db)

    def create_product(self, data: ProductCreate) -> Product:
        """
        Crea un nuevo producto aplicando validaciones y reglas de negocio.

        Reglas:
        - El nombre del producto debe ser único.
        - Si el producto es de tipo PRODUCIDO, se marca automáticamente
          como vendible y no utilizable en producción.

        Args:
            data (ProductCreate): datos del producto a crear.

        Returns:
            Product: producto creado.

        Raises:
            ValueError: si el producto ya existe.
        """
        existing_product = self.repository.get_by_name(data.name)
        if existing_product:
            raise ValueError("El producto ya existe")

        return self.repository.create(data)

    def get_product(self, product_id: int) -> Optional[Product]:
        """
        Obtiene un producto por su ID.

        Args:
            product_id (int): ID del producto.

        Returns:
            Optional[Product]: producto encontrado o None.
        """
        return self.repository.get(product_id)

    def list_all_products(self) -> list[Product]:
        """
        Lista todos los productos registrados.

        Returns:
            list[Product]: listado completo.
        """
        return self.repository.list_all()

    def list_active_products(self) -> list[Product]:
        """
        Lista únicamente los productos activos.

        Returns:
            list[Product]: productos activos.
        """
        return self.repository.list_active()
    
    def list_active_product_options(self) -> list[ProductOption]:
        """
        Lista únicamente los productos activos sin sobre carga innecesaria.

        Returns:
            list[Product]: productos activos.
        """
        products = self.repository.list_active()
        return [
            ProductOption.model_validate(product, from_attributes=True)
            for product in products
        ]

    def update_product(self, product_id: int, data: ProductUpdate) -> Optional[Product]:
        """
        Actualiza un producto existente.

        Reglas:
        - El producto debe existir.
        - Si se actualiza el nombre, no puede repetirse en otro producto.
        - Si el producto queda como PRODUCIDO, se fuerza:
          is_sellable=True e is_usable_in_production=False.

        Args:
            product_id (int): ID del producto.
            data (ProductUpdate): datos parciales de actualización.

        Returns:
            Optional[Product]: producto actualizado.

        Raises:
            ValueError: si el producto no existe o si el nombre ya está en uso.
        """
        existing_product = self.repository.get(product_id)
        if not existing_product:
            raise ValueError("El producto no existe")

        if data.name:
            product_with_same_name = self.repository.get_by_name(data.name)
            if product_with_same_name and product_with_same_name.id != product_id:
                raise ValueError("El nombre del producto ya está en uso por otro producto")

        final_type = data.product_type if data.product_type is not None else existing_product.product_type
        if final_type == ProductType.PRODUCIDO:
            data.is_sellable = True
            data.is_usable_in_production = False

        return self.repository.update(product_id, data)

    def delete_product(self, product_id: int) -> dict:
        """
        Elimina un producto por su ID.

        Args:
            product_id (int): ID del producto.

        Returns:
            bool: True si fue eliminado, False si no existe.
        """
        product = self.repository.get(product_id)
        if not product:
            raise ValueError("El producto no existe")
        
        if product.presentations and len(product.presentations) > 0:
            raise ValueError("No se puede eliminar porque tiene presentaciones")
        
        name = product.name
        self.repository.delete(product)
        return {
            "message": f"El producto {name} ha sido eliminado"
        }

    def toggle_product_status(self, product_id: int) -> bool:
        """
        Alterna el estado activo/inactivo de un producto.

        Args:
            product_id (int): ID del producto.

        Returns:
            bool: nuevo estado activo del producto.

        Raises:
            ValueError: si el producto no existe.
        """
        product = self.repository.get(product_id)
        if not product:
            raise ValueError("El producto no existe")

        return self.repository.toggle_status(product)

    def get_product_presentations(self, product_id: int) -> ProductPresentationsByProduct:
        """
        Obtiene las presentaciones asociadas a un producto.

        Args:
            product_id (int): ID del producto.

        Returns:
            ProductPresentationsByProduct: producto y sus presentaciones.

        Raises:
            ValueError: si el producto no existe.
        """
        product = self.repository.get(product_id)
        if not product:
            raise ValueError("El producto no existe")

        presentations = self.product_presentation_repository.get_by_product_id(product_id)

        return ProductPresentationsByProduct(
            product=ProductSummary.model_validate(product, from_attributes=True),
            presentations=[
                ProductPresentationSummary.model_validate(p, from_attributes=True)
                for p in presentations
            ],
        )

    def list_produced_products(self) -> list[Product]:
        """
        Lista productos de tipo PRODUCIDO.

        Returns:
            list[Product]: productos producidos.
        """
        return self.repository.list_by_type(ProductType.PRODUCIDO)

    def list_active_produced_products(self) -> list[Product]:
        """
        Lista productos activos de tipo PRODUCIDO.

        Returns:
            list[Product]: productos producidos activos.
        """
        return self.repository.list_by_type(ProductType.PRODUCIDO, is_active=True)

    def list_purchased_products(self) -> list[Product]:
        """
        Lista productos de tipo COMPRADO.

        Returns:
            list[Product]: productos comprados.
        """
        return self.repository.list_by_type(ProductType.COMPRADO)

    def list_active_purchased_products(self) -> list[Product]:
        """
        Lista productos activos de tipo COMPRADO.

        Returns:
            list[Product]: productos comprados activos.
        """
        return self.repository.list_by_type(ProductType.COMPRADO, is_active=True)

    def list_sellable_products(self, sucursal_id: int) -> list[ProductRead]:
        """
        Lista productos vendibles junto con su stock actual por sucursal.

        Args:
            sucursal_id (int): sucursal desde donde se consulta el stock.

        Returns:
            list[ProductRead]: productos vendibles con stock calculado.
        """
        sale_bucket = (
            self.inventory_bucket_repository.get_by_code_and_sucursal(
                code="SALE",
                sucursal_id=sucursal_id
            )
        )
        
        if not sale_bucket:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No existe bucket de venta configurado"
            )  
                  
        products = self.repository.list_sellable()
        result: list[ProductRead] = []

        for product in products:
            stock = self.stock_service.get_current_stock(
                sucursal_id=sucursal_id,
                product_id=product.id, # type: ignore
                inventory_bucket_id=sale_bucket.id, # type: ignore
            )
            product_read = ProductRead.model_validate(product, from_attributes=True)
            product_read.stock = stock # type: ignore
            result.append(product_read)

        return result

    def list_products_for_production(self, sucursal_id: int) -> list[ProductRead]:
        """
        Lista productos utilizables en producción junto con su stock actual por sucursal.

        Args:
            sucursal_id (int): sucursal desde donde se consulta el stock.

        Returns:
            list[ProductRead]: productos utilizables en producción con stock calculado.
        """
        production_bucket = (
            self.inventory_bucket_repository.get_by_code_and_sucursal(
                code="PRODUCTION",
                sucursal_id=sucursal_id
            )
        )

        if not production_bucket:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No existe bucket de producción configurado"
            )

        products = self.repository.list_usable_in_production()
        result: list[ProductRead] = []

        for product in products:

            stock = self.stock_service.get_current_stock(
                sucursal_id=sucursal_id,
                product_id=product.id,  # type: ignore
                inventory_bucket_id=production_bucket.id, # type: ignore
            )

            product_read = ProductRead.model_validate(
                product,
                from_attributes=True
            )

            product_read.stock = float(stock)  # normaliza Decimal → float

            result.append(product_read)

        return result
    
    def search_products(
        self,
        search: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ):
        return self.repository.search(
            search=search,
            skip=skip,
            limit=limit,
        )    