from sqlmodel import Session, select
from app.models.company import Company
from app.models.supplier import Supplier
from app.schemas.company import CompanyCreate, CompanyUpdate
class CompanyRepository:
    """
    Repositorio para manejar operaciones CRUD sobre Company.
    Interactúa directamente con la base de datos.
    """
    
    def __init__(self, db:Session):
        self.db = db
        
    def create(self, company: CompanyCreate) -> Company:
        company = Company(**company.model_dump(exclude_unset=True))
        self.db.add(company)
        self.db.commit()
        self.db.refresh(company)
        return company        
    
    def get(self, company_id: int) -> Company:
        return self.db.get(Company, company_id)
    
    def get_by_name(self, name: str) -> Company:
        return self.db.exec(select(Company).where(Company.name == name)).first()
    
    def get_by_document(self, document: str) -> Company:
        return self.db.exec(select(Company).where(Company.document_id == document)).first()
    
    def list_all(self) -> list[Company]:
        return list(self.db.exec(select(Company)).all())
    
    def list_enabled(self) -> list[Company]:
        return list(
            self.db.exec(
                select(Company).where(Company.is_active == True)
            ).all()
        )
    
    def update(self, company_id: int, data: CompanyUpdate) -> Company:
        company = self.get(company_id)
        if not company:
            return None
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(company, key, value)
        self.db.add(company)
        self.db.commit()
        self.db.refresh(company)
        return company
    
    def toggle_company_status(self, company: Company) -> None:
        company.is_active = not company.is_active
        self.db.commit()
        self.db.refresh(company)

    
    def delete(self, company_id: int) -> bool:
        company = self.get(company_id)
        if not company:
            return False
        self.db.delete(company)
        self.db.commit()
        return True
    
    def get_suppliers_by_company_id(self, company_id: int) -> list[Supplier]:
        statement = select(Supplier).where(Supplier.company_id == company_id)
        return list(self.db.exec(statement).all())
    
    def has_suppliers(self, company_id: int) -> bool:
        statement = select(Supplier).where(Supplier.company_id == company_id)
        return self.db.exec(statement).first() is not None