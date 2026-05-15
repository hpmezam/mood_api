from sqlmodel import Session, select
from app.models.inventory_bucket import InventoryBucket
from typing import Optional

class InventoryBucketRepository:
    def __init__(self, db: Session):
        self.db = db
        
    def create(self, data: InventoryBucket) -> InventoryBucket:
        self.db.add(data)
        self.db.commit()
        self.db.refresh(data)
        return data
    
    def get(self, id: int) -> Optional[InventoryBucket]:
        statement = select(InventoryBucket).where(InventoryBucket.id == id)
        return self.db.exec(statement).first()
    
    def list_all(self) -> list[InventoryBucket]:
        statement = select(InventoryBucket)
        return list(self.db.exec(statement).all())
    
    def list_enabled(self) -> list[InventoryBucket]:
        statement = select(InventoryBucket).where(InventoryBucket.is_active == True)
        return list(self.db.exec(statement).all())
    
    def list_by_sucursal(self, sucursal_id: int) -> list[InventoryBucket]:
        statement = (
            select(InventoryBucket)
            .where(InventoryBucket.sucursal_id == sucursal_id)
            .order_by(InventoryBucket.id) # type: ignore
        )
        return list(self.db.exec(statement).all())
    
    def list_by_sucursal_enabled(self, sucursal_id: int) -> list[InventoryBucket]:
        statement = (
            select(InventoryBucket)
            .where(
                InventoryBucket.sucursal_id == sucursal_id,
                InventoryBucket.is_active == True,
            )
            .order_by(InventoryBucket.id) # type: ignore
        )
        return list(self.db.exec(statement).all())
    
    def get_by_code_and_sucursal(
        self,
        code: str,
        sucursal_id: int
    ) -> Optional[InventoryBucket]:
        statement = select(InventoryBucket).where(
            InventoryBucket.code == code,
            InventoryBucket.sucursal_id == sucursal_id
        )
        return self.db.exec(statement).first()
    
    def update(self, data: InventoryBucket) -> InventoryBucket:
        self.db.add(data)
        self.db.commit()
        self.db.refresh(data)
        return data
    
    def delete(self, data: InventoryBucket) -> None:
        self.db.delete(data)
        self.db.commit()