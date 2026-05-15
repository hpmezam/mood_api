from sqlmodel import Session, select
from app.repositories.permission_repository import PermissionRepository
from app.schemas.permission import PermissionCreate, PermissionUpdate
from app.models.permission import Permission
class PermissionService:
    """
    Lógica de negocio de Permission.
    Aquí podemos agregar reglas, validaciones y auditoría.
    """
    
    def __init__(self, db: Session):
        self.rep_repo = PermissionRepository(db)
        
    def create_permission(self, data: PermissionCreate) -> Permission:
        code = (data.code or "").strip().upper()
        
        if not code:
            raise ValueError("El código del permiso es obligatorio")
        
        existing_permission = self.rep_repo.get_by_code(code)
        if existing_permission:
            raise ValueError(f"Ya existe un permiso con el código '{code}'")
        
        payload = data.model_copy(update={"code": code})
        return self.rep_repo.create(payload)
    
    def get_permission(self, permission_id: int) -> Permission | None:
        return self.rep_repo.get(permission_id)
        
    def list_permissions(self) -> list[Permission]:
        return self.rep_repo.list_all()
    
    def list_permissions_enabled(self) -> list[Permission]:
        return self.rep_repo.list_enabled()
    
    def update_permission(
        self,
        permission_id: int,
        data: PermissionUpdate
    ) -> Permission | None:
        permission = self.rep_repo.get(permission_id)
        if not permission:
            return None

        update_data = data.model_dump(exclude_unset=True)

        # Validar code si viene en la petición
        if "code" in update_data:
            code = (update_data["code"] or "").strip().upper()

            if not code:
                raise ValueError("El código del permiso es obligatorio")

            existing_permission = self.rep_repo.get_by_code(code)
            if existing_permission and existing_permission.id != permission_id:
                raise ValueError(f"Ya existe un permiso con el código '{code}'")

            update_data["code"] = code

        # Limpiar description vacía
        if "description" in update_data and update_data["description"] is not None:
            description = update_data["description"].strip()
            update_data["description"] = description if description else None

        return self.rep_repo.update(permission_id, update_data)
    
    def delete_permission(self, permission_id: int) -> bool:
        # Verificar si el permiso tiene relaciones antes de eliminar
        if self.rep_repo.has_relations(permission_id):
            raise ValueError("No se puede eliminar el PERMISO seleccionado porque tiene un rol asociado. "
                "Puede desactivarlo en su lugar.")
        return self.rep_repo.delete(permission_id)
    
    def toggle_permission_status(self, permission_id: int) -> bool:
        permission = self.rep_repo.get(permission_id)
        if not permission:
            raise ValueError("Permiso no encontrado")
        self.rep_repo.toggle_permission_status(permission)
        return permission.is_active