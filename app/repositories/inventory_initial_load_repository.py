from typing import List, Optional
from sqlmodel import Session, select

from app.models.inventory_initial_load import InventoryInitialLoad
from app.utils.inventory import InventoryInitialLoadStatus

class InventoryInitialLoadRepository:

    def __init__(self, db: Session):
        self.db = db

    def create(self, sucursal_id: int, user_sucursal_id: int, notes: str | None = None) -> InventoryInitialLoad:
        obj = InventoryInitialLoad(
            sucursal_id=sucursal_id,
            user_sucursal_id=user_sucursal_id,
            notes=notes
        )
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get(self, load_id: int) -> Optional[InventoryInitialLoad]:
        return self.db.get(InventoryInitialLoad, load_id)

    def list(self, sucursal_id: Optional[int] = None) -> List[InventoryInitialLoad]:
        statement = select(InventoryInitialLoad)

        if sucursal_id is not None:
            statement = statement.where(InventoryInitialLoad.sucursal_id == sucursal_id)

        return list(self.db.exec(statement).all())

    def update(self, obj: InventoryInitialLoad, data) -> InventoryInitialLoad:
        if data.notes is not None:
            obj.notes = data.notes

        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def save(self, obj: InventoryInitialLoad) -> InventoryInitialLoad:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, obj: InventoryInitialLoad):
        self.db.delete(obj)
        self.db.commit()
        
    def get_current_draft_by_sucursal(self, sucursal_id: int) -> Optional[InventoryInitialLoad]:
        statement = select(InventoryInitialLoad).where(
            InventoryInitialLoad.sucursal_id == sucursal_id,
            InventoryInitialLoad.status == InventoryInitialLoadStatus.DRAFT
        ).order_by(InventoryInitialLoad.id.desc()) # type: ignore
    
        return self.db.exec(statement).first()
    
    def exists_confirmed_by_sucursal(self, sucursal_id: int) -> bool:
        statement = (
            select(InventoryInitialLoad)
            .where(
                InventoryInitialLoad.sucursal_id == sucursal_id,
                InventoryInitialLoad.status == InventoryInitialLoadStatus.CONFIRMED
            )
        )
        return self.db.exec(statement).first() is not None