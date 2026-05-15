from fastapi import APIRouter, HTTPException,Depends, status
from pydantic import BaseModel
from typing import List
from sqlmodel import Session
from app.db.session import get_db
from app.services.company_service import CompanyService
from app.schemas.company import CompanyCreate, CompanyRead, CompanyUpdate
from app.utils.auth import get_current_user

router = APIRouter(
    prefix="/companies", 
    tags=["Companies"], 
    dependencies=[Depends(get_current_user)]
)

@router.post("/", response_model=CompanyRead)
def create_company(company: CompanyCreate, db: Session = Depends(get_db)):
    '''**Crea una nueva empresa aplicando reglas de negocio.**
    **Reglas:**
    - No puede existir otra empresa con el mismo nombre o documento.
    '''
    service = CompanyService(db)
    try:
        return service.create_company(company)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.get("/", response_model=List[CompanyRead])
def list_companies(db: Session = Depends(get_db)):
    service = CompanyService(db)
    return service.list_companies()

@router.get("/enabled", response_model=List[CompanyRead])
def list_active_companies(db: Session = Depends(get_db)):
    service = CompanyService(db)
    return service.list_companies_enabled()

@router.get("/{id}", response_model=CompanyRead)
def get_company(id: int, db: Session = Depends(get_db)):
    service = CompanyService(db)
    company = service.get_company(id)
    if not company:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found")
    return company

@router.put("/{id}", response_model=CompanyRead)
def update_company(id: int, company: CompanyUpdate, db: Session = Depends(get_db)):
    service = CompanyService(db)
    try:
        updated_company = service.update_company(id, company)
        if not updated_company:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found")
        return updated_company
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.delete("/{id}")
def delete_company(id: int, db: Session = Depends(get_db)):
    service = CompanyService(db)
    try:
        deleted_company = service.delete_company(id)
        if not deleted_company:
            raise ValueError("Company not found")
        return {"message": "La empresa fue eliminada exitosamente"}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.patch("/{id}/toggle-status")
def toggle_company_status(id: int, db: Session = Depends(get_db)):
    service = CompanyService(db)
    try:
        is_active = service.toggle_company_status(id)
        return {
            "message": "El estado de la EMPRESA ha sido actualizado",
            "is_active": is_active
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )