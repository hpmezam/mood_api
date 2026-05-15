from typing import Optional

from fastapi import (
    APIRouter, 
    Depends, 
    HTTPException, 
    Query, 
    status
)
from sqlmodel import Session

from app.utils.auth import get_current_user
from app.db.session import get_db
from app.schemas.inventory_bucket import (
    InventoryBucketCreate,
    InventoryBucketRead,
    InventoryBucketUpdate
)
from app.services.inventory_bucket_service import InventoryBucketService

router = APIRouter(
    prefix="/inventory-buckets",
    tags=["Inventory Buckets"],
    dependencies=[Depends(get_current_user)]
)

# @router.post(
#     "/", 
#     response_model=InventoryBucketRead, 
#     status_code=status.HTTP_201_CREATED
# )
# def create_inventory_bucket(
#     data: InventoryBucketCreate,
#     db: Session = Depends(get_db)
# ):
#     service = InventoryBucketService(db)
#     try:
#         return service.create(data)
#     except ValueError as e:
#         raise HTTPException(
#             status_code=status.HTTP_400_BAD_REQUEST,
#             detail=str(e)
#         )
        
@router.get("/", response_model=list[InventoryBucketRead])
def get_inventory_buckets(
    sucursal_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current = Depends(get_current_user)
):
    service = InventoryBucketService(db)
    is_admin = current["context"]["is_superadmin"]
    
    if is_admin:
        if sucursal_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Debes enviar sucursal_id como query param siendo superadmin"
            )
        return service.list_by_sucursal(sucursal_id)
    
    user_sucursal_id = current["context"]["sucursal"]["id"]
    return service.list_by_sucursal(user_sucursal_id)

@router.get("/enabled", response_model=list[InventoryBucketRead])
def get_inventory_buckets_enabled(
    sucursal_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current = Depends(get_current_user)
):
    service = InventoryBucketService(db)
    is_admin = current["context"]["is_superadmin"]
    
    if is_admin:
        if sucursal_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Debes enviar sucursal_id como query param siendo superadmin"
            )
        return service.list_by_sucursal_enabled(sucursal_id)
    
    user_sucursal_id = current["context"]["sucursal"]["id"]
    return service.list_by_sucursal_enabled(user_sucursal_id)