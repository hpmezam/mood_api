from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session
from typing import List, Optional
from app.utils.auth import get_current_user
from app.db.session import get_db
from app.schemas.user_sucursal_permission import (
    UserSucursalPermissionCreate, 
    UserSucursalPermissionRead, 
    UserSucursalPermissionRevoke
)
from app.services.user_sucursal_permission_service import UserSucursalPermissionService

router = APIRouter(prefix="/user-sucursal-permissions", tags=["UserSucursalPermissions"], dependencies=[Depends(get_current_user)])
# ----------------------------
# CRUD UserSucursalPermission
# ----------------------------
# Create UserSucursalPermission
@router.post("/", response_model=UserSucursalPermissionRead)
def create_user_sucursal_permission(
    user_sucursal_permission: UserSucursalPermissionCreate,
    db: Session = Depends(get_db)
):
    service = UserSucursalPermissionService(db)
    try:
        return service.create_user_sucursal_permission(user_sucursal_permission)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
# List UserSucursalPermissions       
@router.get("/", response_model=List[UserSucursalPermissionRead])
def list_user_sucursal_permissions(db: Session = Depends(get_db)):
    service = UserSucursalPermissionService(db)
    return service.list_user_sucursal_permissions()
# Get UserSucursalPermission by ID
@router.get("/{user_sucursal_permission_id}", response_model=UserSucursalPermissionRead)
def get_user_sucursal_permission(
    user_sucursal_permission_id: int,
    db: Session = Depends(get_db)
):
    service = UserSucursalPermissionService(db)
    result = service.get_user_sucursal_permission(user_sucursal_permission_id)
    if not result:
        raise HTTPException(status_code=404, detail="UserSucursalPermission not found")
    return result
# Revoke UserSucursalPermission
@router.patch("/{user_sucursal_permission_id}", response_model=UserSucursalPermissionRead)
def revoke_user_sucursal_permission(
    user_sucursal_permission_id: int,
    user_sucursal_permission: UserSucursalPermissionRevoke,
    db: Session = Depends(get_db)
):
    service = UserSucursalPermissionService(db)
    result = service.revoke_user_sucursal_permission(user_sucursal_permission_id, user_sucursal_permission)
    if not result:
        raise HTTPException(status_code=404, detail="UserSucursalPermission not found")
    return result
