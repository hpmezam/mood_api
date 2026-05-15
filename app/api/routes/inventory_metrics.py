from sqlmodel import Session
from fastapi import APIRouter, Depends, Query, HTTPException
from app.utils.auth import get_current_user
from app.db.session import get_db

from app.services.user_sucursal_service import UserSucursalService
from app.services.inventory_metrics_service import InventoryMetricsService

router =  APIRouter(
    prefix="/inventory",
    tags=["Metrics"],
     dependencies=[Depends(get_current_user)]
)

@router.get("/metrics/product-status")
def get_product_status(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    context = current_user["context"]
    sucursal_id = context["sucursal"]["id"]
       
    service = InventoryMetricsService(db)
    return service.get_product_status_summary(sucursal_id)