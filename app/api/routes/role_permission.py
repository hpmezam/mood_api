from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session
from typing import List, Optional
from app.models import role_permission
from app.schemas.role_permission import RolePermissionCreate, RolePermissionRead, RolePermissionRevoke,RolePermissionList, RoleWithAllPermissions
from app.services.role_permission_service import RolePermissionService
from app.db.session import get_db
from app.utils.auth import get_current_user
router = APIRouter(prefix="/role-permissions", tags=["RolePermissions"], dependencies=[Depends(get_current_user)])
# ----------------------------
# CRUD RolePermission
# ----------------------------
# Create RolePermission
@router.post("/", response_model=RolePermissionRead)
def create_role_permission(
    role_permission: RolePermissionCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """**Crea una nueva asignación de permiso a un rol. Valida que el rol y el permiso existan y estén activos.**
    **Reglas de negocio:**
    - El rol debe existir y estar activo.
    - El permiso debe existir y estar activo.
    - No se pueden asignar permisos a roles inactivos.
    """
    service = RolePermissionService(db)
    try:
        user = current_user["user"].id
        print("user encontrado:", user)
        return service.create_role_permission(role_permission, user)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
 # List RolePermissions       
@router.get("/", response_model=List[RolePermissionRead])
def list_role_permissions(db: Session = Depends(get_db)):
    """**Lista todas las asignaciones de permisos a roles.**"""
    service = RolePermissionService(db)
    return service.list_role_permissions()
# List RolePermissions by Role ID
@router.get("/by-role/{role_id}", response_model=List[RolePermissionRead])
def list_role_permissions_by_role(
    role_id: int,
    db: Session = Depends(get_db)
):
    """**Lista todas las asignaciones de permisos para un rol específico.**"""
    service = RolePermissionService(db)
    return service.list_role_permissions_by_role(role_id)
#Listar permisos activos por rol
@router.get("/{role_id}/permissions", response_model=RolePermissionList)
def list_active_role_permissions_by_role(
    role_id: int,
    db: Session = Depends(get_db)
):
    """**Lista todos los permisos activos para un rol específico.**"""
    service = RolePermissionService(db)
    return service.list_active_role_permissions_by_role(role_id)
# Get RolePermission by ID
@router.get("/{role_permission_id}", response_model=RolePermissionRead)
def get_role_permission(
    role_permission_id: int,
    db: Session = Depends(get_db)
):
    """**Obtiene una asignación de permiso a un rol por su ID.**"""
    service = RolePermissionService(db)
    result = service.get_role_permission(role_permission_id)
    if not result:
        raise HTTPException(status_code=404, detail="RolePermission not found")
    return result
# Revoke RolePermission
@router.patch("/{role_permission_id}", response_model=RolePermissionRead)
def revoke_role_permission(
    role_permission_id: int,
    role_permission: RolePermissionRevoke,
    db: Session = Depends(get_db)
):
    """**Revoca una asignación de permiso a un rol. Valida que la asignación exista y que el permiso esté activo.**"""
    service = RolePermissionService(db)
    try:
        result = service.revoke_role_permission(role_permission_id, role_permission)
        if not result:
            raise HTTPException(status_code=404, detail="RolePermission not found")
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
# Agrega este endpoint al final del archivo
@router.get("/{role_id}/all-permissions", response_model=RoleWithAllPermissions)
def get_role_with_all_permissions(
    role_id: int,
    db: Session = Depends(get_db)
):
    """**Obtiene el rol con todos los permisos del sistema, indicando cuáles están asignados.**
    
    Útil para renderizar un checklist en el frontend.
    """
    service = RolePermissionService(db)
    try:
        return service.get_role_permissions_with_all(role_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))