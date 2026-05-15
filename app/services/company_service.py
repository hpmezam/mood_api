from sqlmodel import Session
from app.repositories.company_repository import CompanyRepository
from app.schemas.company import CompanyCreate, CompanyUpdate
from app.models.company import Company


class CompanyService:
    """
    Servicio para manejar la lógica de negocio relacionada con Company.
    Utiliza el CompanyRepository para interactuar con la base de datos.
    """

    def __init__(self, db: Session):
        self.repository = CompanyRepository(db)

    def create_company(self, data: CompanyCreate) -> Company:
        existing_company = self.repository.get_by_name(data.name)
        if existing_company:
            raise ValueError("Ya existe una empresa con ese nombre o documento.")

        document_company = self.repository.get_by_document(data.document_id) # type: ignore
        
        if document_company:
            raise ValueError("Ya existe una empresa con ese documento.")

        return self.repository.create(data)

    def get_company(self, company_id: int) -> Company | None:
        return self.repository.get(company_id)

    def list_companies(self) -> list[Company]:
        return self.repository.list_all()

    def list_companies_enabled(self) -> list[Company]:
        return self.repository.list_enabled()

    def update_company(self, company_id: int, data: CompanyUpdate) -> Company | None:
        existing_company = self.repository.get_by_name(data.name) # type: ignore
        if existing_company and existing_company.id != company_id:
            raise ValueError("Ya existe otra empresa con ese nombre .")

        document_company = self.repository.get_by_document(data.document_id) # type: ignore
        if document_company and document_company.id != company_id:
            raise ValueError("Ya existe otra empresa con ese documento.")

        return self.repository.update(company_id, data)

    def toggle_company_status(self, company_id: int) -> bool:
        company = self.repository.get(company_id)
        if not company:
            raise ValueError("Empresa no encontrada")
        self.repository.toggle_company_status(company)
        return company.is_active

    def delete_company(self, company_id: int) -> bool:
        existing_company = self.repository.get(company_id)
        if not existing_company:
            raise ValueError("La empresa no existe.")

        has_suppliers = self.repository.has_suppliers(company_id)
        if has_suppliers:
            raise ValueError(
                "No se puede eliminar la empresa porque tiene proveedores asociados."
            )

        return self.repository.delete(company_id)