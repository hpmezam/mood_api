from pydantic import BaseModel, ConfigDict
from typing import List, Optional
from datetime import datetime

from app.schemas.sucursal import SucursalSummary
from app.schemas.supplier import SupplierSummary


class ProductPresentationReport(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
class SaleItemReport(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    sale_id: int
    product_presentation: ProductPresentationReport
    quantity: int
    unit_price: float
class SaleReport(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sale_date: datetime
    total_amount: float
    sale_items: List[SaleItemReport]
class DailySalesReport(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    date: datetime
    total_sales: float
    total_amount: float
    total_items_sold: int
    sales: List[SaleReport]
class SalesByDateReport(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    start_date: datetime
    end_date: datetime
    total_sales: float
    total_amount: float
    total_items_sold: int
    sales: List[SaleReport]
class PurchaseItemReport(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    purchase_id: int
    product_presentation: ProductPresentationReport
    quantity: int
    unit_price: float
class PurchaseReport(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    supplier: SupplierSummary
    sucursal: SucursalSummary
    purchase_date: datetime
    total_amount: float
    purchase_items: List[PurchaseItemReport]
class DailyPurchaseReport(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    date: datetime
    total_purchases: float
    total_amount: float
    purchases: List[PurchaseReport]