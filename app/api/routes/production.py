from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session

from app.db.session import get_db
from app.schemas.production import (
    ProductionCreate,
    ProductionReportRow,
    ProductionReportSummaryRow,
    ProductionResponse,
    ProductionUpdate,
    ProductionDailyRow
)
from app.services.production_service import ProductionService
from app.utils.auth import get_current_user

router = APIRouter(
    prefix="/productions",
    tags=["Productions"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/", response_model=ProductionResponse, status_code=status.HTTP_201_CREATED)
def create_production(
    production: ProductionCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Crea una producción con:
    - consumptions: productos que salen del stock
    - outputs: productos que ingresan al stock
    """
    service = ProductionService(db)

    try:
        return service.create_production(production, current_user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/report", response_model=List[ProductionReportRow])
def report_productions(
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
    product_id: Optional[int] = Query(default=None),
    person_id: Optional[int] = Query(default=None),
    sucursal_id: Optional[int] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    context = current_user["context"]

    if context["is_superadmin"]:
        if not sucursal_id:
            raise HTTPException(status_code=400, detail="Debe especificar una sucursal")
    else:
        sucursal_id = context["sucursal"]["id"]

    service = ProductionService(db)

    return service.get_production_report(
        sucursal_id=sucursal_id,
        date_from=date_from,
        date_to=date_to,
        product_id=product_id,
        person_id=person_id,
        skip=skip,
        limit=limit,
    )


@router.get("/report/summary", response_model=List[ProductionReportSummaryRow])
def report_productions_summary(
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
    product_id: Optional[int] = Query(default=None),
    person_id: Optional[int] = Query(default=None),
    sucursal_id: Optional[int] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    context = current_user["context"]

    if context["is_superadmin"]:
        if not sucursal_id:
            raise HTTPException(status_code=400, detail="Debe especificar una sucursal")
    else:
        sucursal_id = context["sucursal"]["id"]

    service = ProductionService(db)

    return service.get_summary(
        sucursal_id=sucursal_id, # type: ignore
        date_from=date_from,
        date_to=date_to,
        product_id=product_id,
        person_id=person_id,
        limit=limit,
    )


@router.get("/daily-summary", response_model=List[ProductionDailyRow])
def production_daily_summary(
    target_date: Optional[date] = Query(default=None),
    person_id: Optional[int] = Query(default=None),
    sucursal_id: Optional[int] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    context = current_user["context"]

    if context["is_superadmin"]:
        if not sucursal_id:
            raise HTTPException(status_code=400, detail="Debe especificar una sucursal")
    else:
        sucursal_id = context["sucursal"]["id"]

    service = ProductionService(db)

    return service.get_daily_summary(
        sucursal_id=sucursal_id, # type: ignore
        target_date=target_date,
        person_id=person_id,
        skip=skip,
        limit=limit,
    )

@router.get("/{production_id}", response_model=ProductionResponse)
def get_production(
    production_id: int,
    db: Session = Depends(get_db),
):
    service = ProductionService(db)
    try:
        return service.get_production(production_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/", response_model=List[ProductionResponse])
def get_all_productions(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    db: Session = Depends(get_db),
):
    service = ProductionService(db)
    return service.get_all_productions(skip=skip, limit=limit)


@router.put("/{production_id}", response_model=ProductionResponse)
def update_production(
    production_id: int,
    production: ProductionUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = ProductionService(db)
    try:
        return service.update_production(production_id, production, current_user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{production_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_production(
    production_id: int,
    db: Session = Depends(get_db),
):
    service = ProductionService(db)
    try:
        service.delete_production(production_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))