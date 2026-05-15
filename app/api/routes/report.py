from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session
from typing import List
from app.schemas.reporte import DailySalesReport, SalesByDateReport, DailyPurchaseReport
from app.services.report_service import ReportService
from app.db.session import get_db
from app.models.sale import Sale
import datetime
from app.utils.auth import get_current_user
router = APIRouter(prefix="/reports", tags=["Reports"], dependencies=[Depends(get_current_user)])
# Reporte de ventas del dia de hoy
@router.get("/sales-today", response_model=DailySalesReport)
def get_sales_today_report(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    """**Obtiene un reporte de las ventas realizadas en el día de hoy.**"""
    service = ReportService(db)
    context = current_user["context"] 
    is_superadmin=context["is_superadmin"]
    if is_superadmin:
        return service.get_sales_today_report()
    sucursal_id = context["sucursal"]["id"]
    return service.get_sales_today_report(sucursal_id=sucursal_id)
#Reporte de ventas por rango de fechas
@router.get("/sales-by-date", response_model=SalesByDateReport)
def get_sales_by_date_report(start_date: str, end_date: str, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    """**Obtiene un reporte de las ventas realizadas en una fecha específica.**"""
    service = ReportService(db)
    context = current_user["context"] 
    is_superadmin=context["is_superadmin"]
    if is_superadmin:
        return service.get_sales_by_date_report(start_date, end_date)
    sucursal_id = context["sucursal"]["id"]
    return service.get_sales_by_date_report(start_date, end_date, sucursal_id=sucursal_id)
#Reporte de compras del dia de hoy
#@router.get("/purchases-today", response_model=DailyPurchaseReport)
def get_purchases_today_report(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    """**Obtiene un reporte de las compras realizadas en el día de hoy.**"""
    service = ReportService(db)
    context = current_user["context"] 
    is_superadmin=context["is_superadmin"]
    if is_superadmin:
        return service.get_purchases_today_report()
    sucursal_id = context["sucursal"]["id"]
    return service.get_purchases_today_report(sucursal_id=sucursal_id)
#Dashboard 
@router.get("/dashboard")
def get_dashboard_report(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    """**Obtiene un reporte para el dashboard con las ventas y compras del día.**"""
    service = ReportService(db)
    context = current_user["context"] 
    is_superadmin=context["is_superadmin"]
    if is_superadmin:
        return service.get_dashboard_report()
    sucursal_id = context["sucursal"]["id"]
    return service.get_dashboard_report(sucursal_id=sucursal_id)
