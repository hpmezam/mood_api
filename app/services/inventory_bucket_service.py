from sqlmodel import Session
from app.repositories.inventory_bucket_repository import InventoryBucketRepository
from app.schemas.inventory_bucket import (
    InventoryBucketCreate,
    InventoryBucketRead,
    InventoryBucketUpdate
)
from app.models.inventory_bucket import InventoryBucket

class InventoryBucketService:
    def __init__(self, db: Session):
        self.ib_repo = InventoryBucketRepository(db)
        
    def create(self, data: InventoryBucketCreate) -> InventoryBucket:
        existing = self.ib_repo.get_by_code_and_sucursal(
            code=data.code.value if hasattr(data.code, "value") else str(data.code),
            sucursal_id=data.sucursal_id
        )
        if existing:
            raise ValueError(
                f"Ya existe un bucket con el código '{data.code}' en esa sucursal"
            )
            
        bucket = InventoryBucket(**data.model_dump())
        return self.ib_repo.create(bucket)
    
    def get(self, id: int) -> InventoryBucket:
        bucket = self.ib_repo.get(id)
        if not bucket:
            raise ValueError(f"InventoryBucket con id {id} no existe.")
        return bucket
       
    def list_all(self) -> list[InventoryBucket]:
        return self.ib_repo.list_all()
    
    def list_enabled(self) -> list[InventoryBucket]:
        return self.ib_repo.list_enabled()
    
    def list_by_sucursal(
        self,
        sucursal_id: int
    ) -> list[InventoryBucket]:
        return self.ib_repo.list_by_sucursal(sucursal_id)
    
    def list_by_sucursal_enabled(
        self,
        sucursal_id: int
    ) -> list[InventoryBucket]:
        return self.ib_repo.list_by_sucursal_enabled(sucursal_id)
    
    def update(
        self,
        id: int,
        data: InventoryBucketUpdate
    ) -> InventoryBucket:
        bucket = self.ib_repo.get(id)
        if not bucket:
            raise ValueError(f"InventoryBucket con id {id} no existe.")
        
        update_data = data.model_dump(exclude_unset=True)
        
        if "code" in update_data:
            new_code = update_data["code"]
            existing = self.ib_repo.get_by_code_and_sucursal(
                code=new_code.value if hasattr(new_code, "value") else str(new_code),
                sucursal_id=bucket.sucursal_id
            )
            if existing and existing.id != bucket.id:
                raise ValueError(
                    f"Ya existe otro bucket con el código '{new_code}' en esa sucursal."
                )
                
        for key, value in update_data.items():
            setattr(bucket, key, value)
            
        return self.ib_repo.update(bucket)
    
    def delete(self, id: int) -> None:
            bucket = self.ib_repo.get(id)
            if not bucket:
                raise ValueError(f"InventoryBucket con id {id} no existe.")
            self.ib_repo.delete(bucket)