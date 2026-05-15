from typing import Optional
from app.schemas.sale import SaleSearch
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session
from app.db.session import get_db
from app.services.sale_service import SaleService
from typing import List
from app.schemas.sale import SaleCreate, SaleResponse, SaleUpdate, SaleResume
from app.utils.auth import get_current_user
router = APIRouter(prefix="/sales", tags=["Sales"], dependencies=[Depends(get_current_user)])
# ----------------------------
# CRUD Sale
# ----------------------------
#    Crea una nueva venta con sus items
@router.post("/", response_model=SaleResponse, status_code=201)
def create_sale(
    sale: SaleCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    try:
        context = current_user["context"]
        user = current_user["user"]

        if context["is_superadmin"]:
            raise HTTPException(
                status_code=400,
                detail="Superadmin no puede crear ventas, debe seleccionar una sucursal"
            )

        sucursal = context.get("sucursal")
        if not sucursal or not sucursal.get("id"):
            raise HTTPException(
                status_code=400,
                detail="No se pudo determinar la sucursal desde el contexto del usuario"
            )

        service = SaleService(db)
        created_sale = service.create_sale(
            sale_data=sale,
            current_user=user,
            sucursal_id=sucursal["id"],
        )
        return created_sale

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
#Obtiene una venta específica con todos sus items
@router.get("/{id}", response_model=SaleResponse)
def get_sale(id: int, db: Session = Depends(get_db)):
    """**Obtiene los detalles de una venta específica por su ID, incluyendo sus items.**"""
    service = SaleService(db)
    try:
        sale = service.get_sale(id)
        return sale
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
#Obtiene todas las ventas con sus items
@router.get("/", response_model=List[SaleResume])
def get_all_sales(search_params: SaleSearch = Depends(),sucursal_id: Optional[int] = None, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    """**Obtiene una lista de todas las ventas registradas, incluyendo sus items.**"""
    service = SaleService(db)
   # try:
    context = current_user["context"]
    if context["is_superadmin"]:
        if not sucursal_id:
            raise HTTPException(400, "Debe especificar una sucursal")
    sales = service.get_all_sales(search_params,sucursal_id)
    return sales
   # except ValueError as e:
   #     raise HTTPException(status_code=400, detail=str(e))

@router.put("/{sale_id}", response_model=SaleResponse)
def update_sale(sale_id: int, sale: SaleUpdate, db: Session = Depends(get_db)):
    """**Actualiza los detalles de una venta específica por su ID.**"""
    service = SaleService(db)
    try:
        updated_sale = service.update_sale(sale_id, sale)
        return updated_sale
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
#Elimina una venta y todos sus items
@router.delete("/{sale_id}", status_code=204)
def delete_sale(sale_id: int, db: Session = Depends(get_db)):
    """**Elimina una venta específica por su ID, junto con todos sus items.**"""
    service = SaleService(db)
    try:
        service.delete_sale(sale_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
