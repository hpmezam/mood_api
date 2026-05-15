from fastapi import APIRouter, HTTPException,Depends, status
from typing import List
from sqlmodel import Session

from app.db.session import get_db
from app.services.role_service import RoleService
from app.schemas.role import RoleCreate, RoleRead, RoleUpdate, RoleReadWithRelations
from app.utils.auth import get_current_user

router = APIRouter(
    prefix="/roles",
    tags=["Roles"],
    dependencies=[Depends(get_current_user)]
)

# ----------------------------
# Crear rol
# ----------------------------
@router.post("/", response_model=RoleRead, status_code=status.HTTP_201_CREATED)
def create_role(
    role: RoleCreate, 
    db: Session = Depends(get_db)
):
    """
    **Crea un nuevo rol aplicando reglas de negocio.**

    **Reglas:**
    - El nombre del rol debe ser único

    **Args:**
    - `role` (RoleCreate): datos del rol a crear
    - `db` (Session, optional): sesión de base de datos

    **Returns:**
    - `RoleRead`: rol creado

    **Raises:**
    - `HTTPException 400`: si el nombre ya existe o hay conflicto
    """
   
    service = RoleService(db)
    try:
        return service.create_role(role)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# ----------------------------
# Listar todos los roles
# ----------------------------
@router.get("/", response_model=List[RoleRead])
def list_roles(db: Session = Depends(get_db)):
    """
    **Retorna todos los roles registrados.**

    **Args:**
    - `db` (Session, optional): sesión de base de datos

    **Returns:**
    - `List[RoleRead]`: lista completa de roles
    """
    service = RoleService(db)
    return service.list_roles()

# ------------------------------------------------------------------
# Listar roles activos
# ------------------------------------------------------------------
@router.get("/enabled", response_model=List[RoleRead])
def list_active_roles(db: Session = Depends(get_db)):
    """
    **Retorna únicamente las roles activos.**
    
    **Uso:**
    - Listas desplegables
    - Operaciones donde solo se permiten roles habilitados
    """
    service = RoleService(db)
    return service.list_roles_enabled()


# ----------------------------
# Obtener rol por ID
# ----------------------------
@router.get("/{id}", response_model=RoleRead)
def get_role(id: int, db: Session = Depends(get_db)):
    """
    **Obtiene un rol por su ID.**

    **Args:**
    - `id` (int): ID del rol
    - `db` (Session, optional): sesión de base de datos

    **Returns:**
    - `RoleRead`: rol encontrado

    **Raises:**
    - `HTTPException 404`: si no existe el rol
    """
    service = RoleService(db)
    result = service.get_role(id)
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    return result


# ----------------------------
# Actualizar rol
# ----------------------------
@router.put("/{id}", response_model=RoleRead)
def update_role(id: int, role: RoleUpdate, db: Session = Depends(get_db)):
    """
    **Actualiza un rol existente.**

    **Reglas:**
    - El nombre debe seguir siendo único
    - Solo se actualizan los campos enviados

    **Args:**
    - `id` (int): ID del rol
    - `role` (RoleUpdate): datos a actualizar
    - `db` (Session, optional): sesión de base de datos

    **Returns:**
    - `RoleRead`: rol actualizado

    **Raises:**
    - `HTTPException 404`: si el rol no existe
    - `HTTPException 400`: si hay conflicto de nombre
    """
    service = RoleService(db)
    try:
        result = service.update_role(id, role)
        if not result:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return result


# ----------------------------
# Obtener rol con relaciones por ID
# ----------------------------
@router.get("/{id}/relations", response_model=RoleReadWithRelations)
def get_role_with_relations(id: int, db: Session = Depends(get_db)):
    """
    **Obtiene un rol junto con sus relaciones**
    (usuarios y permisos asignados).

    **Args:**
    - `id` (int): ID del rol
    - `db` (Session, optional): sesión de base de datos

    **Returns:**
    - `RoleReadWithRelations`: rol con relaciones

    **Raises:**
    - `HTTPException 404`: si no existe el rol
    """
    service = RoleService(db)
    result = service.get_role_with_relations(id)
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    return result


# ----------------------------
# Listar roles con relaciones
# ----------------------------
@router.get("/with-relations/", response_model=List[RoleReadWithRelations])
def list_roles_with_relations(db: Session = Depends(get_db)):
    """
    **Retorna todos los roles junto con sus relaciones**
    (usuarios y permisos asignados).

    **Args:**
    - `db` (Session, optional): sesión de base de datos

    **Returns:**
    - `List[RoleReadWithRelations]`: roles con relaciones
    """
    service = RoleService(db)
    return service.list_roles_with_relations()


# ----------------------------
# Activar / Desactivar rol
# ----------------------------
@router.patch("/{id}/toggle-status")
def toggle_role_status(id: int, db: Session = Depends(get_db)):
    """
    **Alterna el estado activo/inactivo de un rol.**

    **Uso:**
    - Deshabilitar roles sin eliminar registros
    - Mantener trazabilidad histórica

    **Args:**
    - `id` (int): ID del rol
    - `db` (Session, optional): sesión de base de datos

    **Returns:**
    - `dict`: mensaje de confirmación y estado final del rol

    **Raises:**
    - `HTTPException 400`: si el rol no existe
    """
    service = RoleService(db)
    try:
        is_active = service.toggle_role_status(id)
        return {
            "message": "El estado del ROL ha sido actualizado exitosamente",
            "is_active": is_active
        }
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# ----------------------------
# Eliminar rol
# ----------------------------
@router.delete("/{id}")
def delete_role(id: int, db: Session = Depends(get_db)):
    """
    **Elimina un rol del sistema.**

    **Restricciones:**
    - No se permite eliminar roles con usuarios o permisos asociados

    **Args:**
    - `id` (int): ID del rol
    - `db` (Session, optional): sesión de base de datos

    **Returns:**
    - `dict`: mensaje de confirmación

    **Raises:**
    - `HTTPException 404`: si el rol no existe
    - `HTTPException 400`: si el rol tiene relaciones activas
    """
    service = RoleService(db)
    try:
        success = service.delete_role(id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
        return {"message": "Role deleted successfully"}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))