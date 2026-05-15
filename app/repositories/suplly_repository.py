from sqlmodel import Session, select
from app.models.suplly import Suplly
from typing import Optional
from app.schemas.suplly import SupllyCreate, SupllyUpdate
class SupllyRepository:
    """
    Repositorio para manejar operaciones CRUD sobre Suplly.
    Interactúa directamente con la base de datos.
    """
    
    def __init__(self, db:Session):
        self.db = db
        
    def create(self, data: SupllyCreate) -> Suplly:
        suplly = Suplly(**data.model_dump(exclude_unset=True))
        self.db.add(suplly)
        self.db.commit()
        self.db.refresh(suplly)
        return suplly
    
    def get(self, suplly_id: int) -> Optional[Suplly]:
        return self.db.get(Suplly, suplly_id)
    def list_all(self) -> list[Suplly]:
        return list(self.db.exec(select(Suplly)).all())
    def update(self, suplly_id: int, data: SupllyUpdate) -> Optional[Suplly]:
        suplly = self.get(suplly_id)
        if not suplly:
            return None
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(suplly, key, value)
        self.db.add(suplly)
        self.db.commit()
        self.db.refresh(suplly)
        return suplly

    def get_by_name(self, name: str) -> Optional[Suplly]:
        return self.db.exec(select(Suplly).where(Suplly.name == name)).first()
    def toggle_status(self, suplly: Suplly) -> bool:
        suplly.is_active = not suplly.is_active
        self.db.add(suplly)
        self.db.commit()
        self.db.refresh(suplly)
        return suplly.is_active
    def list_active(self) -> list[Suplly]:
        return list(self.db.exec(select(Suplly).where(Suplly.is_active == True)).all())
    def delete(self, suplly_id: int) -> bool:
        suplly = self.get(suplly_id)
        if not suplly:
            return False
        self.db.delete(suplly)
        self.db.commit()
        return True