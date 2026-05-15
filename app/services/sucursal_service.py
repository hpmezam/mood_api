import datetime
from sqlmodel import Session, select
from fastapi import HTTPException, status
from app.models.user_sucursal import UserSucursal
from app.repositories.sucursal_repository import SucursalRepository
from app.schemas.sucursal import (
    SucursalBase, 
    SucursalCreate, 
    SucursalUpdate, 
    SucursalRead,
    UsuariosPorSucursal
    )
from app.models.sucursal import Sucursal
from app.models.person import Person
from app.models.user import User
from app.models.inventory_bucket import InventoryBucket
from app.repositories.user_sucursal_repository import UserSucursalRepository
from app.repositories.stock_movement_repository import StockMovementRepository
from app.repositories.user_repository import UserRepository
from app.utils.inventory import InventoryBucketCode

class SucursalService:
    """
    Lógica de negocio de Sucursal.
    Aquí podemos agregar reglas, validaciones y auditoría.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.repository = SucursalRepository(db)
        self.user_repo = UserRepository(db)
        
    def _create_default_buckets(self, sucursal_id: int) -> None:
        buckets = [
            InventoryBucket(
                sucursal_id=sucursal_id,
                code=InventoryBucketCode.GENERAL,
                name="Bodega General",
                description="Inventario principal",
                is_active=True
            ),
            InventoryBucket(
                sucursal_id=sucursal_id,
                code=InventoryBucketCode.PRODUCTION,
                name="Producción",
                description="Inventario para producción",
                is_active=True
            ),
            InventoryBucket(
                sucursal_id=sucursal_id,
                code=InventoryBucketCode.SALE,
                name="Venta",
                description="Inventario listo para venta",
                is_active=True
            ),
        ]
        
        for bucket in buckets:
            self.db.add(bucket)
        
    def create(self, data: SucursalCreate) -> Sucursal:       
        existing_name = self.repository.get_by_name(data.name)
        if existing_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"El nombre de la sucursal {data.name} ya existe"
            )
        
        sucursal = Sucursal(
            name = data.name,
            address = data.address,
            phone = data.phone,
            owner_person_id = data.owner_person_id
        )
        
        try:
            sucursal = self.repository.create(sucursal)
            self._create_default_buckets(sucursal.id) # type: ignore
            self.db.commit()
            self.db.refresh(sucursal)
            return sucursal
        except Exception as e:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"No se pudo crear la sucursal y sus buckets: {str(e)}"
            ) 
    
    def get_sucursal(self, sucursal_id: int) -> Sucursal | None:
        return self.repository.get(sucursal_id)
        
    def list_sucursales(self) -> list[Sucursal]:
        return self.repository.list_all()
    
    def update_sucursal(self, sucursal_id: int, data: SucursalUpdate) -> Sucursal | None:
        sucursal=self.repository.get(sucursal_id)
        if not sucursal:
            raise ValueError("Sucursal no encontrada")
        nombre_existente = self.repository.db.exec(
            select(Sucursal).where(Sucursal.name == data.name, Sucursal.id != sucursal_id)
        ).first()
        if nombre_existente:
            raise ValueError(f"Ya existe una sucursal con el nombre {data.name}")
        return self.repository.update(sucursal_id, data)
    
    def activate_sucursal(self, sucursal_id: int) -> Sucursal | None:
        sucursal= self.repository.get(sucursal_id)
        if not sucursal:
            raise ValueError("Sucursal no encontrada")
        if sucursal.is_active:
            raise ValueError("La sucursal ya está activa")
        return self.repository.activate_sucursal(sucursal_id)
    
    def deactivate_sucursal(self, sucursal_id: int) -> Sucursal | None:
        sucursal= self.repository.get(sucursal_id)
        if not sucursal:
            raise ValueError("Sucursal no encontrada")
        # Revisar si ya está inactiva
        if not sucursal.is_active:
            raise ValueError("La sucursal ya está inactiva")
        # Revisar si hay usuarios asociados
        users = UserSucursalRepository(self.repository.db).list_by_sucursal(sucursal_id)
        if users:
            raise ValueError("No se puede desactivar la sucursal porque tiene usuarios asociados")
        return self.repository.deactivate_sucursal(sucursal_id)
    
    def list_active_sucursales(self) -> list[Sucursal]:
        all_sucursales = self.repository.list_all()
        return [sucursal for sucursal in all_sucursales if sucursal.is_active]
    
    def list_inactive_sucursales(self) -> list[Sucursal]:
        all_sucursales = self.repository.list_all()
        return [sucursal for sucursal in all_sucursales if not sucursal.is_active]
    
    def delete_sucursal(self, sucursal_id: int) -> dict:
        sucursal = self.repository.get(sucursal_id)
        if not sucursal:
            raise ValueError("Sucursal no encontrada")
        #Revisar si hay usuarios asociados
        if sucursal.users and len(sucursal.users)>0:
            raise ValueError(
                "No se puede eliminar la sucursal porque tiene UserSucursal asociados."
                "Puede desactivarla en su lugar."
            )
        name = f'{sucursal.name}'
        self.repository.delete(sucursal)
        return {
            'message': f'La sucursal {name} fue eliminada correctamente'
        }
   
    # ----------------------------
    # Activar / Desactivar 
    # ---------------------------- 
    def toggle_sucursal_status(self, sucursal_id: int) -> bool:
        sucursal= self.repository.get(sucursal_id)
        if not sucursal:
            raise ValueError("Sucursal no encontrada")
        
        self.repository.toggle_sucursal_status(sucursal)
        return sucursal.is_active
    
    