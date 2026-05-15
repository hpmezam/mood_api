from fastapi import APIRouter, Depends
from sqlmodel import Session
from typing import List, Optional

from app.db.session import get_db
from app.schemas.inventory_initial_load_item import (
    InventoryInitialLoadItemCreate,
    InventoryInitialLoadItemUpdate,
    InventoryInitialLoadItemRead,
    InventoryInitialLoadItemsTableResponse
)
from app.services.inventory_initial_load_item_service import InventoryInitialLoadItemService

router = APIRouter(
    prefix="/inventory-initial-loads",
    tags=["Inventory Initial Load Items"]
)


@router.post("/{initial_load_id}/items", response_model=InventoryInitialLoadItemRead)
def create_initial_load_item(
    initial_load_id: int,
    data: InventoryInitialLoadItemCreate,
    db: Session = Depends(get_db)
):
    """
    **Agrega un item a una carga de inventario inicial.**

    Este endpoint registra un producto dentro de una carga inicial de inventario,
    utilizando una presentación específica del producto.

    **Proceso interno:**
    - Valida que la carga exista
    - Valida que la carga esté en estado `DRAFT`
    - Valida que el producto exista y esté activo
    - Valida que la presentación exista, esté activa y pertenezca al producto
    - Congela el `conversion_factor` histórico desde la presentación
    - Calcula `quantity_base = quantity * conversion_factor`
    - Calcula `total_cost = quantity * unit_cost_without_tax`

    **Reglas de negocio:**
    - No se puede repetir la misma `product_presentation_id` dentro de una misma carga
    - Solo se pueden agregar items a cargas en estado `DRAFT`

    **Args:**
    - `initial_load_id (int)`: ID de la carga de inventario inicial
    - `data (InventoryInitialLoadItemCreate)`: datos del item a registrar

    **Returns:**
    - `InventoryInitialLoadItemRead`

    **Raises:**
    - `HTTPException 404`: si la carga, producto o presentación no existen
    - `HTTPException 400`: si la carga no está en `DRAFT`, si la presentación no pertenece al producto
      o si ya existe un item con esa presentación dentro de la carga
    """
    service = InventoryInitialLoadItemService(db)
    return service.create(initial_load_id, data)


@router.get("/{initial_load_id}/items", response_model=List[InventoryInitialLoadItemRead])
def list_initial_load_items(
    initial_load_id: int,
    db: Session = Depends(get_db)
):
    """
    **Obtiene la lista de items de una carga de inventario inicial.**

    Permite consultar todos los productos registrados dentro de una carga
    de inventario inicial.

    **Args:**
    - `initial_load_id (int)`: ID de la carga

    **Returns:**
    - `List[InventoryInitialLoadItemRead]`

    **Raises:**
    - `HTTPException 404`: si la carga no existe
    """
    service = InventoryInitialLoadItemService(db)
    return service.list_by_initial_load(initial_load_id)


@router.get("/{initial_load_id}/items/table", response_model=InventoryInitialLoadItemsTableResponse)
def get_initial_load_items_table(
    initial_load_id: int,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    **Obtiene una vista optimizada para la tabla de items del inventario inicial.**

    Este endpoint está diseñado para tablas grandes y devuelve únicamente
    los campos necesarios para renderizar la grilla.

    **Características:**
    - Incluye nombres de producto y presentación
    - Permite búsqueda por producto o presentación
    - Soporta paginación mediante `skip` y `limit`
    - Retorna el valor total valorizado de la carga

    **Args:**
    - `initial_load_id (int)`: ID de la carga
    - `search (optional)`: texto de búsqueda por nombre de producto o presentación
    - `skip (int)`: desplazamiento para paginación
    - `limit (int)`: número máximo de filas por página

    **Returns:**
    - `InventoryInitialLoadItemsTableResponse`

    **Raises:**
    - `HTTPException 404`: si la carga no existe
    """
    service = InventoryInitialLoadItemService(db)
    return service.get_table(
        initial_load_id=initial_load_id,
        search=search,
        skip=skip,
        limit=limit,
    )


@router.get("/items/{item_id}", response_model=InventoryInitialLoadItemRead)
def get_initial_load_item(
    item_id: int,
    db: Session = Depends(get_db)
):
    """
    **Obtiene un item de inventario inicial por su ID.**

    **Args:**
    - `item_id (int)`: ID del item

    **Returns:**
    - `InventoryInitialLoadItemRead`

    **Raises:**
    - `HTTPException 404`: si el item no existe
    """
    service = InventoryInitialLoadItemService(db)
    return service.get(item_id)


@router.put("/items/{item_id}", response_model=InventoryInitialLoadItemRead)
def update_initial_load_item(
    item_id: int,
    data: InventoryInitialLoadItemUpdate,
    db: Session = Depends(get_db)
):
    """
    **Actualiza un item de inventario inicial.**

    Solo se permite modificar items cuyo encabezado `InventoryInitialLoad`
    se encuentre en estado `DRAFT`.

    **Campos actualizables:**
    - `quantity`
    - `unit_cost_without_tax`

    **Proceso interno:**
    - Recalcula `quantity_base`
    - Recalcula `total_cost`
    - Mantiene congelado el `conversion_factor` original

    **Args:**
    - `item_id (int)`: ID del item
    - `data (InventoryInitialLoadItemUpdate)`: datos a modificar

    **Returns:**
    - `InventoryInitialLoadItemRead`

    **Raises:**
    - `HTTPException 404`: si el item no existe
    - `HTTPException 400`: si la carga ya no está en `DRAFT`
    """
    service = InventoryInitialLoadItemService(db)
    return service.update(item_id, data)


@router.delete("/items/{item_id}")
def delete_initial_load_item(
    item_id: int,
    db: Session = Depends(get_db)
):
    """
    **Elimina un item de inventario inicial.**

    Solo se puede eliminar si la carga padre está en estado `DRAFT`.

    **Args:**
    - `item_id (int)`: ID del item a eliminar

    **Returns:**
    - Mensaje de confirmación

    **Raises:**
    - `HTTPException 404`: si el item no existe
    - `HTTPException 400`: si la carga ya fue confirmada o cancelada
    """
    service = InventoryInitialLoadItemService(db)
    service.delete(item_id)
    return {"message": "Initial load item deleted successfully"}