from pydantic import BaseModel
from typing import Optional
from app.utils.inventory import InventoryBucketCode
from datetime import datetime

class InventoryBucketBase(BaseModel):
    sucursal_id: int
    code: InventoryBucketCode
    name: str
    description: Optional[str] = None
    is_active: bool = True
    
    
class InventoryBucketCreate(InventoryBucketBase):
    pass

class InventoryBucketUpdate(BaseModel):
    code: Optional[InventoryBucketCode] = None
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
    
class InventoryBucketRead(InventoryBucketBase):
    id: int
    created_at: datetime
    
    model_config = {"from_attributes": True}