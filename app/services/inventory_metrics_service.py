from sqlmodel import Session
from app.repositories.product_stock_repository import ProductStockRepository
class InventoryMetricsService:
    
    def __init__(self, db: Session):
        self.ps_repo = ProductStockRepository(db)
           
    def get_product_status_summary(self, sucursal_id: int):
        return self.ps_repo.get_product_status_summary(sucursal_id)