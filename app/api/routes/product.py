from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from app.db.session import get_db
from app.schemas.product import (
    ProductCreate,
    ProductPaginationResponse,
    ProductRead,
    ProductStatusToggleResponse,
    ProductUpdate,
    ProductOption,
)
from app.schemas.product_presentation import ProductPresentationsByProduct, ProductPresentationOption
from app.services.product_service import ProductService
from app.services.product_presentation_service import ProductPresentationService
from app.utils.auth import get_current_user


router = APIRouter(
    prefix="/products",
    tags=["Products"],
    dependencies=[Depends(get_current_user)]
)


@router.post("/", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    """
    Crea un nuevo producto.

    Reglas de negocio:
    - El nombre del producto debe ser único.
    - El tipo de producto es obligatorio.
    - La unidad base es obligatoria.
    - Si el producto es de tipo PRODUCIDO, se marca automáticamente como:
      - `is_sellable = True`
      - `is_usable_in_production = False`

    Args:
        product (ProductCreate): datos del producto a registrar.
        db (Session): sesión activa de base de datos.

    Returns:
        ProductRead: producto creado.

    Raises:
        HTTPException 400: si el nombre ya existe o los datos incumplen reglas de negocio.
    """
    service = ProductService(db)
    try:
        return service.create_product(product)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/", response_model=List[ProductRead])
def list_products(db: Session = Depends(get_db)):
    """
    Obtiene el listado completo de productos registrados.

    Args:
        db (Session): sesión activa de base de datos.

    Returns:
        List[ProductRead]: listado de productos.
    """
    service = ProductService(db)
    return service.list_all_products()

@router.get("/search", response_model=ProductPaginationResponse)
def search_products(
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
):
    service = ProductService(db)

    return service.search_products(
        search=search,
        skip=skip,
        limit=limit,
    )
       
@router.get("/enabled", response_model=List[ProductRead])
def list_active_products(db: Session = Depends(get_db)):
    """
    Obtiene el listado de productos activos.

    Args:
        db (Session): sesión activa de base de datos.

    Returns:
        List[ProductRead]: listado de productos activos.
    """
    service = ProductService(db)
    return service.list_active_products()

@router.get("/enabled/options", response_model=List[ProductOption])
def list_active_product_options(db: Session = Depends(get_db)):
    """
    Obtiene un listado liviano de productos activos para selects y autocompletes.
    """
    service = ProductService(db)
    return service.list_active_product_options()


@router.get("/produced", response_model=List[ProductRead])
def list_produced_products(db: Session = Depends(get_db)):
    """
    Obtiene todos los productos de tipo PRODUCIDO.

    Args:
        db (Session): sesión activa de base de datos.

    Returns:
        List[ProductRead]: productos producidos.
    """
    service = ProductService(db)
    return service.list_produced_products()


@router.get("/produced/enabled", response_model=List[ProductRead])
def list_active_produced_products(db: Session = Depends(get_db)):
    """
    Obtiene productos activos de tipo PRODUCIDO.

    Args:
        db (Session): sesión activa de base de datos.

    Returns:
        List[ProductRead]: productos producidos activos.
    """
    service = ProductService(db)
    return service.list_active_produced_products()


@router.get("/purchased", response_model=List[ProductRead])
def list_purchased_products(db: Session = Depends(get_db)):
    """
    Obtiene todos los productos de tipo COMPRADO.

    Args:
        db (Session): sesión activa de base de datos.

    Returns:
        List[ProductRead]: productos comprados.
    """
    service = ProductService(db)
    return service.list_purchased_products()


@router.get("/purchased/enabled", response_model=List[ProductRead])
def list_active_purchased_products(db: Session = Depends(get_db)):
    """
    Obtiene productos activos de tipo COMPRADO.

    Args:
        db (Session): sesión activa de base de datos.

    Returns:
        List[ProductRead]: productos comprados activos.
    """
    service = ProductService(db)
    return service.list_active_purchased_products()


@router.get("/sellable", response_model=List[ProductRead])
def list_sellable_products(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Obtiene productos vendibles junto con su stock actual
    para la sucursal del usuario autenticado.

    Restricción:
    - El superadministrador no puede consultar este endpoint
      porque no opera sobre una sucursal específica.

    Args:
        db (Session): sesión activa de base de datos.
        current_user: contexto del usuario autenticado.

    Returns:
        List[ProductRead]: productos vendibles con stock.

    Raises:
        HTTPException 400: si el usuario es superadministrador.
    """
    context = current_user["context"]

    if context["is_superadmin"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El superadministrador no puede listar productos vendibles sin contexto de sucursal"
        )

    sucursal_id = context["sucursal"]["id"]
    service = ProductService(db)
    return service.list_sellable_products(sucursal_id=sucursal_id)


@router.get("/usable-in-production", response_model=List[ProductRead])
def list_products_for_production(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Obtiene productos utilizables en producción junto con su stock actual
    para la sucursal del usuario autenticado.

    Restricción:
    - El superadministrador no puede consultar este endpoint
      porque no opera sobre una sucursal específica.

    Args:
        db (Session): sesión activa de base de datos.
        current_user: contexto del usuario autenticado.

    Returns:
        List[ProductRead]: productos utilizables en producción con stock.

    Raises:
        HTTPException 400: si el usuario es superadministrador.
    """
    context = current_user["context"]

    if context["is_superadmin"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El superadministrador no puede listar productos para producción sin contexto de sucursal"
        )

    sucursal_id = context["sucursal"]["id"]
    service = ProductService(db)
    return service.list_products_for_production(sucursal_id=sucursal_id)


@router.get("/{id}", response_model=ProductRead)
def get_product(id: int, db: Session = Depends(get_db)):
    """
    Obtiene un producto por su identificador.

    Args:
        id (int): ID del producto.
        db (Session): sesión activa de base de datos.

    Returns:
        ProductRead: detalle del producto.

    Raises:
        HTTPException 404: si el producto no existe.
    """
    service = ProductService(db)
    result = service.get_product(id)

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producto no encontrado"
        )

    return result


@router.put("/{id}", response_model=ProductRead)
def update_product(id: int, product: ProductUpdate, db: Session = Depends(get_db)):
    """
    Actualiza parcialmente un producto existente.

    Reglas:
    - El producto debe existir.
    - Si se modifica el nombre, debe seguir siendo único.
    - Si el producto queda como PRODUCIDO, se aplican automáticamente:
      - `is_sellable = True`
      - `is_usable_in_production = False`

    Args:
        id (int): ID del producto a actualizar.
        product (ProductUpdate): datos parciales a actualizar.
        db (Session): sesión activa de base de datos.

    Returns:
        ProductRead: producto actualizado.

    Raises:
        HTTPException 400: si hay conflicto de negocio o el producto no existe.
    """
    service = ProductService(db)

    try:
        return service.update_product(id, product)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.patch("/{id}/toggle-status", response_model=ProductStatusToggleResponse)
def toggle_product_status(id: int, db: Session = Depends(get_db)):
    """
    Alterna el estado activo/inactivo de un producto.

    Args:
        id (int): ID del producto.
        db (Session): sesión activa de base de datos.

    Returns:
        ProductStatusToggleResponse: mensaje de operación y estado final.

    Raises:
        HTTPException 400: si el producto no existe.
    """
    service = ProductService(db)

    try:
        is_active = service.toggle_product_status(id)
        return ProductStatusToggleResponse(
            message="Estado del producto actualizado correctamente",
            is_active=is_active
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{id}", status_code=status.HTTP_200_OK)
def delete_product(id: int, db: Session = Depends(get_db)):
    """
    Elimina un producto por su identificador.

    Args:
        id (int): ID del producto.
        db (Session): sesión activa de base de datos.

    Returns:
        None

    Raises:
        HTTPException 404: si el producto no existe.
    """
    service = ProductService(db)
    try:
        return service.delete_product(id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/{id}/presentations", response_model=ProductPresentationsByProduct)
def get_product_presentations(id: int, db: Session = Depends(get_db)):
    """
    Obtiene todas las presentaciones asociadas a un producto.

    Args:
        id (int): ID del producto.
        db (Session): sesión activa de base de datos.

    Returns:
        ProductPresentationsByProduct: producto y listado de presentaciones.

    Raises:
        HTTPException 400: si el producto no existe.
    """
    service = ProductService(db)

    try:
        return service.get_product_presentations(id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
        
@router.get("/{id}/presentations/options", response_model=List[ProductPresentationOption])
def get_product_presentation_options(id: int, db: Session = Depends(get_db)):
    """
    Obtiene un listado liviano de presentaciones activas de un producto.

    Este endpoint está orientado a selects y autocompletes, retornando
    únicamente los campos mínimos necesarios para la interfaz:
    - `id`
    - `name`
    - `conversion_factor`
    - `barcode`

    Args:
        id (int): ID del producto.
        db (Session): sesión activa de base de datos.

    Returns:
        List[ProductPresentationOption]: presentaciones activas del producto.

    Raises:
        HTTPException 400: si el producto no existe.
    """
    service = ProductPresentationService(db)

    try:
        return service.get_product_presentation_options(id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )