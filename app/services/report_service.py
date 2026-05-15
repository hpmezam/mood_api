from sqlmodel import Session, select
from typing import Optional, List 
from app.repositories.sale_repository import SaleRepository
from app.repositories.purchase_repository import PurchaseRepository
from app.models.sale import Sale
from app.models.purchase import Purchase
import datetime
from app.schemas.reporte import DailySalesReport, SaleReport, SalesByDateReport
class ReportService:
    def __init__(self, session: Session):
        self.session = session
        self.sale_repository = SaleRepository(session)
        self.purchase_repository = PurchaseRepository(session)
    #Reporte de ventas del dia de hoy
    def get_sales_today_report(self,sucursal_id: int | None = None) -> DailySalesReport:
        today = datetime.date.today()
        sales = self.sale_repository.get_sales_by_date(today, sucursal_id=sucursal_id)
        total_amount = sum(sale.total_amount for sale in sales)
        total_items_sold = sum(item.quantity for sale in sales for item in sale.sale_items)
        return DailySalesReport(
            date=today,
            total_sales=len(sales),
            total_amount=total_amount,
            total_items_sold=total_items_sold,
            sales=[SaleReport.from_orm(sale) for sale in sales]
        )
    #Reporte de ventas por rango de fechas
    def get_sales_by_date_report(self, start_date: str, end_date: str, sucursal_id: int | None = None) -> SalesByDateReport:
        try:
            start_date_obj = datetime.datetime.strptime(start_date, "%Y-%m-%d").date()
            end_date_obj = datetime.datetime.strptime(end_date, "%Y-%m-%d").date()
        except ValueError:
            raise ValueError("Fecha inválida. El formato debe ser YYYY-MM-DD.")
        sales = self.sale_repository.get_sales_by_date_range(start_date_obj, end_date_obj, sucursal_id=sucursal_id)
        total_amount = sum(sale.total_amount for sale in sales)
        total_items_sold = sum(item.quantity for sale in sales for item in sale.sale_items)
        return SalesByDateReport(
            start_date=start_date_obj,
            end_date=end_date_obj,
            total_sales=len(sales),
            total_amount=total_amount,
            total_items_sold=total_items_sold,
            sales=[SaleReport.from_orm(sale) for sale in sales]
        )
    def get_purchases_today_report(self, sucursal_id: int | None = None):
        today = datetime.date.today()
        purchases = self.purchase_repository.get_purchases_by_date(today, sucursal_id=sucursal_id)
        total_amount = sum(purchase.total_amount for purchase in purchases)
        total_items_purchased = sum(item.quantity for purchase in purchases for item in purchase.purchase_items)
        return {
            "date": today,
            "total_purchases": len(purchases),
            "total_amount": total_amount,
            "total_items_purchased": total_items_purchased,
            "purchases": [purchase for purchase in purchases]
        }
    #
    def get_dashboard_report(self, sucursal_id: int | None = None):
        today = datetime.date.today()
        sales = self.sale_repository.get_sales_by_date(today, sucursal_id=sucursal_id)
        purchases = self.purchase_repository.get_purchases_by_date(today, sucursal_id=sucursal_id)
        total_sales_amount = sum(sale.total_amount for sale in sales)
        total_purchases_amount = sum(purchase.total_amount for purchase in purchases)
        return {
            "date": today,
            "total_sales": len(sales),
            "total_sales_amount": total_sales_amount,
            "total_purchases": len(purchases),
            "total_purchases_amount": total_purchases_amount,
            "profit": total_sales_amount - total_purchases_amount
        }
    
