from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session
from typing import List, Optional
from fastapi import Query

from app.db.session import get_db
from app.utils.auth import get_current_user
from app.schemas.inventory_initial_load import (
    InventoryInitialLoadCreate,
    InventoryInitialLoadUpdate,
    InventoryInitialLoadRead
)
from app.services.inventory_initial_load_service import InventoryInitialLoadService

router = APIRouter(
    prefix="/inventory-initial-loads",
    tags=["Inventory Initial Loads"],
    dependencies=[Depends(get_current_user)]
)


@router.post(
    "/",
    response_model=InventoryInitialLoadRead,
    status_code=status.HTTP_201_CREATED
)

def create_initial_load(
    data: InventoryInitialLoadCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    **Crea una nueva carga de inventario inicial.**

    Esta operación inicia una sesión de carga de inventario en estado `DRAFT`,
    permitiendo agregar, editar o eliminar items antes de confirmarla.

    **Reglas de negocio:**
    - Si el usuario autenticado es **superadmin**, debe enviar `sucursal_id` en el body.
    - Si el usuario autenticado **no es superadmin**, la sucursal se toma automáticamente
      desde su contexto de sesión.
    - La sucursal debe existir y estar activa.
    - El usuario debe tener una asignación activa en la sucursal correspondiente.

    **Flujo típico:**
    1. Crear carga
    2. Agregar items
    3. Confirmar carga
    4. Generar movimientos de stock

    **Returns:**
    - `InventoryInitialLoadRead`: carga creada en estado `DRAFT`.

    **Raises:**
    - `HTTPException 400`: si la sucursal no es válida o está inactiva.
    - `HTTPException 404`: si el usuario no tiene asignación activa en la sucursal.
    """
    service = InventoryInitialLoadService(db)
    return service.create(data, current_user)


@router.get("/", response_model=List[InventoryInitialLoadRead])
def list_initial_loads(
    sucursal_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """
    **Obtiene la lista de cargas de inventario inicial.**

    Permite consultar todas las cargas registradas en el sistema.
    Opcionalmente se pueden filtrar por sucursal.

    **Query Parameters:**
    - `sucursal_id (optional)`: filtra las cargas por sucursal.

    **Returns:**
    - `List[InventoryInitialLoadRead]`
    """
    service = InventoryInitialLoadService(db)
    return service.list(sucursal_id)


@router.get("/current-draft", response_model=Optional[InventoryInitialLoadRead])
def get_current_draft(
    sucursal_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Obtiene la carga inicial en borrador de la sucursal actual.

    - Usuario normal: usa la sucursal del contexto.
    - Superadmin: debe enviar `sucursal_id`.

    Retorna `null` si no existe borrador.
    """
    service = InventoryInitialLoadService(db)
    return service.get_current_draft(current_user=current_user, sucursal_id=sucursal_id)


@router.get("/{load_id}", response_model=InventoryInitialLoadRead)
def get_initial_load(
    load_id: int,
    db: Session = Depends(get_db)
):
    """
    **Obtiene una carga de inventario inicial por su ID.**

    **Args:**
    - `load_id (int)`: ID de la carga.

    **Returns:**
    - `InventoryInitialLoadRead`

    **Raises:**
    - `HTTPException 404`: si la carga no existe.
    """
    service = InventoryInitialLoadService(db)
    return service.get(load_id)


@router.put("/{load_id}", response_model=InventoryInitialLoadRead)
def update_initial_load(
    load_id: int,
    data: InventoryInitialLoadUpdate,
    db: Session = Depends(get_db)
):
    """
    **Actualiza una carga de inventario inicial.**

    Solo se permite modificar una carga en estado `DRAFT`.

    **Args:**
    - `load_id (int)`: ID de la carga.
    - `data (InventoryInitialLoadUpdate)`: datos a actualizar.

    **Returns:**
    - `InventoryInitialLoadRead`

    **Raises:**
    - `HTTPException 404`: si la carga no existe.
    - `HTTPException 400`: si la carga ya fue confirmada o cancelada.
    """
    service = InventoryInitialLoadService(db)
    return service.update(load_id, data)


@router.delete("/{load_id}")
def delete_initial_load(
    load_id: int,
    db: Session = Depends(get_db)
):
    """
    **Elimina una carga de inventario inicial.**

    Solo se puede eliminar si está en estado `DRAFT`.

    **Args:**
    - `load_id (int)`: ID de la carga.

    **Returns:**
    - Mensaje de confirmación.

    **Raises:**
    - `HTTPException 404`: si la carga no existe.
    - `HTTPException 400`: si la carga ya fue confirmada o cancelada.
    """
    service = InventoryInitialLoadService(db)
    service.delete(load_id)
    return {"message": "Initial load deleted successfully"}


@router.post("/{load_id}/confirm", response_model=InventoryInitialLoadRead)
def confirm_initial_load(
    load_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    **Confirma una carga de inventario inicial.**

    Este proceso aplica el inventario al sistema y genera los movimientos
    correspondientes en `StockMovement`, además de actualizar `ProductStock`.

    **Proceso interno:**
    1. Verifica permisos del usuario
    2. Verifica que la carga esté en `DRAFT`
    3. Verifica que existan items
    4. Genera movimientos de stock
    5. Actualiza saldos de inventario
    6. Cambia el estado a `CONFIRMED`

    **Reglas de negocio:**
    - Solo usuarios con permiso `INVENTARIO_INICIAL_CONFIRM` pueden confirmar
    - El superadmin también puede confirmar
    - No se puede confirmar una carga ya procesada
    - No se puede confirmar una carga sin items

    **Args:**
    - `load_id (int)`: ID de la carga

    **Returns:**
    - `InventoryInitialLoadRead`

    **Raises:**
    - `HTTPException 403`: si el usuario no tiene permiso
    - `HTTPException 404`: si la carga no existe
    - `HTTPException 400`: si la carga ya fue procesada o no tiene items
    """
    context = current_user["context"]
    permissions = context.get("permissions", [])

    if not context.get("is_superadmin") and "INVENTARIO_INICIAL_CONFIRM" not in permissions:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para confirmar la carga inicial"
        )

    service = InventoryInitialLoadService(db)
    return service.confirm(load_id)


@router.post("/{load_id}/cancel", response_model=InventoryInitialLoadRead)
def cancel_initial_load(
    load_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    **Cancela una carga de inventario inicial.**

    **Reglas de negocio:**
    - Solo usuarios con permiso `INVENTARIO_INICIAL_CANCELAR` pueden cancelar
    - El superadmin también puede cancelar
    - Solo se puede cancelar una carga en estado `DRAFT`

    **Args:**
    - `load_id (int)`: ID de la carga

    **Returns:**
    - `InventoryInitialLoadRead`

    **Raises:**
    - `HTTPException 403`: si el usuario no tiene permiso
    - `HTTPException 404`: si la carga no existe
    - `HTTPException 400`: si la carga ya fue procesada
    """
    context = current_user["context"]
    permissions = context.get("permissions", [])

    if not context.get("is_superadmin") and "INVENTARIO_INICIAL_CANCELAR" not in permissions:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para cancelar la carga inicial"
        )

    service = InventoryInitialLoadService(db)
    return service.cancel(load_id)

