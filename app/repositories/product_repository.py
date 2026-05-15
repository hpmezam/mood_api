from typing import List, Optional

from sqlmodel import Session, select

from app.models.product import Product, ProductType
from app.schemas.product import ProductCreate, ProductUpdate
from app.models.product_presentation import ProductPresentation
from sqlalchemy import or_, func


class ProductRepository:
    """
    Repositorio para gestionar operaciones CRUD sobre la entidad Product.

    Esta capa interactúa directamente con la base de datos y encapsula
    las consultas y persistencia del modelo.
    """

    def __init__(self, db: Session):
        self.db = db

    def create(self, product_create: ProductCreate) -> Product:
        """
        Crea y persiste un nuevo producto.

        Args:
            product_create (ProductCreate): datos del producto a registrar.

        Returns:
            Product: instancia persistida del producto.
        """
        product = Product(**product_create.model_dump())
        self.db.add(product)
        self.db.commit()
        self.db.refresh(product)
        return product

    def get(self, product_id: int) -> Optional[Product]:
        """
        Obtiene un producto por su identificador.

        Args:
            product_id (int): ID del producto.

        Returns:
            Optional[Product]: producto encontrado o None.
        """
        return self.db.get(Product, product_id)

    def get_by_name(self, name: str) -> Optional[Product]:
        """
        Busca un producto por nombre exacto.

        Args:
            name (str): nombre del producto.

        Returns:
            Optional[Product]: producto encontrado o None.
        """
        statement = select(Product).where(Product.name == name)
        return self.db.exec(statement).first()

    def list_all(self) -> List[Product]:
        """
        Retorna todos los productos registrados.

        Returns:
            List[Product]: listado completo de productos.
        """
        statement = select(Product)
        return list(self.db.exec(statement).all())

    def list_active(self) -> List[Product]:
        """
        Retorna únicamente los productos activos.

        Returns:
            List[Product]: productos activos.
        """
        statement = select(Product).where(Product.is_active == True)
        return list(self.db.exec(statement).all())

    def list_by_type(
        self,
        product_type: ProductType,
        is_active: Optional[bool] = None
    ) -> List[Product]:
        """
        Retorna productos filtrados por tipo y opcionalmente por estado.

        Args:
            product_type (ProductType): tipo de producto a filtrar.
            is_active (Optional[bool]): estado opcional del producto.

        Returns:
            List[Product]: listado de productos filtrados.
        """
        statement = select(Product).where(Product.product_type == product_type)

        if is_active is not None:
            statement = statement.where(Product.is_active == is_active)

        return list(self.db.exec(statement).all())

    def list_sellable(self) -> List[Product]:
        """
        Retorna productos marcados como vendibles y activos.

        Returns:
            List[Product]: productos vendibles.
        """
        statement = select(Product).where(
            Product.is_sellable == True,
            Product.is_active == True
        )
        return list(self.db.exec(statement).all())

    def list_usable_in_production(self) -> List[Product]:
        """
        Retorna productos marcados como utilizables en producción y activos.

        Returns:
            List[Product]: productos utilizables en producción.
        """
        statement = select(Product).where(
            Product.is_usable_in_production == True,
            Product.is_active == True
        )
        return list(self.db.exec(statement).all())

    def update(
        self,
        product_id: int,
        product_update: ProductUpdate
    ) -> Optional[Product]:
        """
        Actualiza parcialmente un producto existente.

        Args:
            product_id (int): ID del producto.
            product_update (ProductUpdate): datos parciales a actualizar.

        Returns:
            Optional[Product]: producto actualizado o None si no existe.
        """
        product = self.get(product_id)
        if not product:
            return None

        update_data = product_update.model_dump(exclude_unset=True)

        for key, value in update_data.items():
            setattr(product, key, value)

        self.db.add(product)
        self.db.commit()
        self.db.refresh(product)
        return product

    def delete(self, product: Product) -> None:
        """
        Elimina un producto por su ID.

        Args:
            product_id (int): ID del producto.

        Returns:
            bool: True si fue eliminado, False si no existe.
        """
        self.db.delete(product)
        self.db.commit()


    def toggle_status(self, product: Product) -> bool:
        """
        Alterna el estado activo/inactivo de un producto.

        Args:
            product (Product): instancia del producto a modificar.

        Returns:
            bool: nuevo estado del producto.
        """
        product.is_active = not product.is_active
        self.db.add(product)
        self.db.commit()
        self.db.refresh(product)
        return product.is_active
    
    def search(
        self,
        search: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ):
        product_table = Product.__table__                       # type: ignore
        presentation_table = ProductPresentation.__table__      # type: ignore

        query = (
            select(Product)
            .distinct()
            .outerjoin(
                presentation_table,
                presentation_table.c.product_id == product_table.c.id,
            )
        )

        count_query = (
            select(func.count(func.distinct(product_table.c.id)))
            .select_from(product_table)
            .outerjoin(
                presentation_table,
                presentation_table.c.product_id == product_table.c.id,
            )
        )   
           
        if search:
            search = search.strip()
            pattern = f"%{search}%"

            filters = or_(
                # nombre producto
                product_table.c.name.ilike(pattern),

                # barcode exacto
                presentation_table.c.barcode == search,

                # barcode parcial
                presentation_table.c.barcode.ilike(pattern),
            )

            query = query.where(filters)
            count_query = count_query.where(filters) 
        
        query = query.order_by(product_table.c.name.asc())
        
        items = self.db.exec(
            query.offset(skip).limit(limit)
        ).all()

        total = self.db.exec(count_query).one()

        return {
            "items": items,
            "total": total,
        }       