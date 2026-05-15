from typing import List

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlmodel import Session

from app.db.session import get_db
from app.schemas.product_presentation import (
    ProductPresentationCreate,
    ProductPresentationEnabled,
    ProductPresentationRead,
    ProductPresentationStatusToggleResponse,
    ProductPresentationUpdate,
    ProductPresentationPurchaseOptionListResponse,
    ProductPresentationSaleOptionListResponse,
    ProductPresentationBarcodeResponse
)
from app.services.product_presentation_service import ProductPresentationService
from app.utils.auth import get_current_user
from app.models.user import User

router = APIRouter(
    prefix="/product-presentations",
    tags=["Product Presentations"],
    dependencies=[Depends(get_current_user)]
)


@router.post("/", response_model=ProductPresentationRead, status_code=status.HTTP_201_CREATED)
def create_product_presentation(
    presentation: ProductPresentationCreate,
    db: Session = Depends(get_db)
):
    """
    Crea una nueva presentación de producto.

    Reglas de negocio:
    - El producto asociado debe existir.
    - El nombre debe ser único dentro del producto.
    - El código de barras, si se informa, debe ser único.
    - Una presentación predeterminada para venta debe estar marcada para venta.
    - Una presentación predeterminada para compra debe estar marcada para compra.
    - Si se marca como predeterminada, reemplaza la predeterminada previa del mismo producto.

    Args:
        presentation (ProductPresentationCreate): datos de la presentación.
        db (Session): sesión activa de base de datos.

    Returns:
        ProductPresentationRead: presentación creada.

    Raises:
        HTTPException 400: si ocurre un conflicto de negocio.
    """
    service = ProductPresentationService(db)
    try:
        return service.create_presentation(presentation)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/", response_model=List[ProductPresentationRead])
def list_product_presentations(db: Session = Depends(get_db)):
    """
    Lista todas las presentaciones de producto registradas.

    Args:
        db (Session): sesión activa de base de datos.

    Returns:
        List[ProductPresentationRead]: listado completo de presentaciones.
    """
    service = ProductPresentationService(db)
    return service.list_all_presentations()


@router.get("/active", response_model=List[ProductPresentationEnabled])
def list_active_product_presentations(db: Session = Depends(get_db)):
    """
    Lista únicamente las presentaciones activas en formato resumido operativo.

    Args:
        db (Session): sesión activa de base de datos.

    Returns:
        List[ProductPresentationEnabled]: presentaciones activas.
    """
    service = ProductPresentationService(db)
    return service.list_active_presentations()


@router.get(
    "/purchase/options",
    response_model=ProductPresentationPurchaseOptionListResponse
)
def list_purchase_product_presentation_options(
    only_purchased_products: bool = True,
    search: str | None = Query(default=None, description="Buscar por producto o presentación"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    Retorna opciones operativas de presentaciones utilizables en compras.

    Filtros aplicados:
    - ProductPresentation.use_for_purchase = True
    - ProductPresentation.is_active = True
    - Product.is_active = True
    - Opcionalmente solo productos tipo COMPRADO
    - Permite búsqueda por nombre de producto o presentación
    - Retorna paginación
    """
    service = ProductPresentationService(db)
    return service.list_purchase_options(
        only_purchased_products=only_purchased_products,
        search=search,
        page=page,
        page_size=page_size
    )
    
@router.get(
    "/sale/options",
    response_model=ProductPresentationSaleOptionListResponse
)
def list_sale_product_presentation_options(
    only_sellable_products: bool = True,
    search: str | None = Query(
        default=None,
        description="Buscar por producto, presentación o código de barras"
    ),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    service = ProductPresentationService(db)

    try:
        user = current_user["user"]
        context = current_user["context"]

        if context["is_superadmin"]:
            raise HTTPException(
                status_code=403,
                detail="El superadmin no puede consultar opciones de venta por sucursal"
            )

        sucursal = context.get("sucursal")
        if not sucursal or not sucursal.get("id"):
            raise HTTPException(
                status_code=400,
                detail="No se pudo determinar la sucursal desde el contexto del usuario"
            )

        return service.list_sale_options(
            current_user=user,
            sucursal_id=sucursal["id"],
            only_sellable_products=only_sellable_products,
            search=search,
            page=page,
            page_size=page_size
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
        
@router.get(
    "/by-barcode/{barcode}",
    response_model=ProductPresentationBarcodeResponse
)
def get_by_barcode(
    barcode: str,
    db: Session = Depends(get_db)
):
    """
    Busca una presentación activa mediante código de barras.

    Este endpoint está pensado para:
    - lectores de código
    - inventario inicial
    - POS
    - compras rápidas

    Retorna:
    - información de la presentación
    - producto asociado
    - factor de conversión
    """

    service = ProductPresentationService(db)

    try:
        return service.get_by_barcode(barcode)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )

@router.get("/{id}", response_model=ProductPresentationRead)
def get_product_presentation(id: int, db: Session = Depends(get_db)):
    """
    Obtiene una presentación de producto por su identificador.

    Args:
        id (int): ID de la presentación.
        db (Session): sesión activa de base de datos.

    Returns:
        ProductPresentationRead: detalle de la presentación.

    Raises:
        HTTPException 404: si la presentación no existe.
    """
    service = ProductPresentationService(db)
    result = service.get_presentation(id)

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Presentación no encontrada"
        )

    return result


@router.put("/{id}", response_model=ProductPresentationRead)
def update_product_presentation(
    id: int,
    presentation: ProductPresentationUpdate,
    db: Session = Depends(get_db)
):
    """
    Actualiza parcialmente una presentación existente.

    Reglas:
    - La presentación debe existir.
    - El nombre debe seguir siendo único dentro del producto.
    - El código de barras, si se modifica, debe seguir siendo único.
    - Una presentación predeterminada para venta debe tener `use_for_sale=True`.
    - Una presentación predeterminada para compra debe tener `use_for_purchase=True`.

    Args:
        id (int): ID de la presentación.
        presentation (ProductPresentationUpdate): datos parciales a actualizar.
        db (Session): sesión activa de base de datos.

    Returns:
        ProductPresentationRead: presentación actualizada.

    Raises:
        HTTPException 400: si ocurre un conflicto de negocio.
    """
    service = ProductPresentationService(db)

    try:
        result = service.update_presentation(id, presentation)
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Presentación no encontrada"
            )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product_presentation(id: int, db: Session = Depends(get_db)):
    """
    Elimina una presentación de producto por su ID.

    Args:
        id (int): ID de la presentación.
        db (Session): sesión activa de base de datos.

    Returns:
        None

    Raises:
        HTTPException 404: si la presentación no existe.
    """
    service = ProductPresentationService(db)
    success = service.delete_presentation(id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Presentación no encontrada"
        )

    return None


@router.patch("/{id}/toggle-status", response_model=ProductPresentationStatusToggleResponse)
def toggle_product_presentation_status(id: int, db: Session = Depends(get_db)):
    """
    Alterna el estado activo/inactivo de una presentación de producto.

    Args:
        id (int): ID de la presentación.
        db (Session): sesión activa de base de datos.

    Returns:
        ProductPresentationStatusToggleResponse: estado final de la presentación.

    Raises:
        HTTPException 404: si la presentación no existe.
    """
    service = ProductPresentationService(db)

    try:
        is_active = service.toggle_presentation_status(id)
        return ProductPresentationStatusToggleResponse(
            message="Estado de la presentación actualizado correctamente",
            is_active=is_active
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
        