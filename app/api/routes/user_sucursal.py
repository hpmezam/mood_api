from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session

from app.db.session import get_db
from app.schemas.sucursal import SucursalRead
from app.schemas.user import UserRead
from app.schemas.user_sucursal import (
    UserProfileUpdate,
    UserSucursalCreate,
    UserSucursalRead,
    UsersBySucursalWithRolesRead,
)
from app.services.user_sucursal_service import UserSucursalService
from app.utils.auth import get_current_user

router = APIRouter(
    prefix="/user_sucursales",
    tags=["UserSucursales"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/", response_model=UserSucursalRead, status_code=status.HTTP_201_CREATED)
def create_user_sucursal(
    user_sucursal: UserSucursalCreate,
    db: Session = Depends(get_db),
):
    service = UserSucursalService(db)
    try:
        return service.create_user_sucursal(user_sucursal)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/", response_model=List[UserSucursalRead])
def list_user_sucursales(db: Session = Depends(get_db)):
    service = UserSucursalService(db)
    return service.list_user_sucursales()


@router.get("/usuarios_con_roles_activos", response_model=UsersBySucursalWithRolesRead)
def list_users_by_sucursal_active(
    sucursal_id: int | None = Query(None, description="ID de la sucursal. Requerido si el usuario es superadmin."),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = UserSucursalService(db)
    context = current_user["context"]

    if context["is_superadmin"]:
        if sucursal_id is None:
            raise HTTPException(status_code=400, detail="Debe especificar una sucursal")
    else:
        sucursal_id = context["sucursal"]["id"]

    return service.list_users_by_sucursal_with_roles(sucursal_id, only_active=True) # type: ignore


@router.get("/usuarios_con_roles", response_model=UsersBySucursalWithRolesRead)
def list_users_by_sucursal_all(
    sucursal_id: int | None = Query(None, description="ID de la sucursal. Requerido si el usuario es superadmin."),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = UserSucursalService(db)
    context = current_user["context"]

    if context["is_superadmin"]:
        if sucursal_id is None:
            raise HTTPException(status_code=400, detail="Debe especificar una sucursal")
    else:
        sucursal_id = context["sucursal"]["id"]

    return service.list_users_by_sucursal_with_roles(sucursal_id, only_active=False) # type: ignore


@router.get("/{user_sucursal_id}", response_model=UserSucursalRead)
def get_user_sucursal(
    user_sucursal_id: int,
    db: Session = Depends(get_db),
):
    service = UserSucursalService(db)
    result = service.get_user_sucursal(user_sucursal_id)
    if not result:
        raise HTTPException(status_code=404, detail="UserSucursal not found")
    return result


@router.get("/user/{user_id}", response_model=List[UserSucursalRead])
def list_user_sucursales_by_user(
    user_id: int,
    db: Session = Depends(get_db),
):
    service = UserSucursalService(db)
    return service.list_user_sucursales_by_user(user_id)


@router.get("/sucursal/{sucursal_id}/active", response_model=List[UserSucursalRead])
def list_active_user_sucursales_by_sucursal(
    sucursal_id: int,
    db: Session = Depends(get_db),
):
    service = UserSucursalService(db)
    return service.list_active_user_sucursales_by_sucursal(sucursal_id)


@router.patch("/{user_sucursal_id}/activate", response_model=UserSucursalRead)
def activate_user_sucursal(
    user_sucursal_id: int,
    db: Session = Depends(get_db),
):
    service = UserSucursalService(db)
    try:
        return service.activate_user_sucursal(user_sucursal_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.patch("/{user_sucursal_id}/deactivate", response_model=UserSucursalRead)
def deactivate_user_sucursal(
    user_sucursal_id: int,
    db: Session = Depends(get_db),
):
    service = UserSucursalService(db)
    try:
        return service.deactivate_user_sucursal(user_sucursal_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{sucursal_id}/usuarios", response_model=List[UserRead])
def get_users_by_sucursal(
    sucursal_id: int,
    db: Session = Depends(get_db),
):
    service = UserSucursalService(db)
    try:
        return service.get_users_by_sucursal(sucursal_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/users/{user_id}/sucursales", response_model=List[SucursalRead])
def get_sucursales_by_user(
    user_id: int,
    db: Session = Depends(get_db),
):
    service = UserSucursalService(db)
    try:
        return service.get_sucursales_by_user(user_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/{user_sucursal_id}/update-profile")
def update_user_sucursal_profile(
    user_sucursal_id: int,
    data: UserProfileUpdate,
    db: Session = Depends(get_db),
):
    service = UserSucursalService(db)
    try:
        message = service.update_by_user_sucursal(user_sucursal_id, data)
        return {"message": message}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.patch("/{user_sucursal_id}/toggle-status")
def toggle_user_sucursal_status(
    user_sucursal_id: int,
    db: Session = Depends(get_db),
):
    service = UserSucursalService(db)
    try:
        is_active = service.toggle_user_sucursal_status(user_sucursal_id)
        return {
            "message": "Relación usuario-sucursal actualizada exitosamente",
            "is_active": is_active,
        }
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{user_sucursal_id}")
def delete_user_sucursal(
    user_sucursal_id: int,
    db: Session = Depends(get_db),
):
    service = UserSucursalService(db)
    try:
        service.delete_user_sucursal(user_sucursal_id)
        return {"message": "Relación usuario-sucursal eliminada exitosamente"}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))