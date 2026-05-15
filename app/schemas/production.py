from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class ProductionConsumptionBase(BaseModel):
    product_id: int
    quantity_base: Decimal = Field(gt=0)


class ProductionConsumptionCreate(ProductionConsumptionBase):
    pass


class ProductionConsumptionResponse(BaseModel):
    id: int
    production_id: int
    product_id: int
    product_name: str
    base_unit: str
    quantity_base: Decimal

    model_config = {"from_attributes": True}


class ProductionOutputBase(BaseModel):
    product_id: int
    quantity_base: Decimal = Field(gt=0)


class ProductionOutputCreate(ProductionOutputBase):
    pass


class ProductionOutputResponse(BaseModel):
    id: int
    production_id: int
    product_id: int
    product_name: str
    base_unit: str
    quantity_base: Decimal

    model_config = {"from_attributes": True}


class ProductionCreate(BaseModel):
    production_date: Optional[datetime] = None
    notes: Optional[str] = Field(default=None, max_length=255)
    consumptions: List[ProductionConsumptionCreate]
    outputs: List[ProductionOutputCreate]

    @field_validator("consumptions")
    @classmethod
    def validate_consumptions(cls, value):
        if not value:
            raise ValueError("Debe existir al menos un consumo en la producción.")
        return value

    @field_validator("outputs")
    @classmethod
    def validate_outputs(cls, value):
        if not value:
            raise ValueError("Debe existir al menos un producto de salida en la producción.")
        return value


class ProductionUpdate(BaseModel):
    production_date: Optional[datetime] = None
    notes: Optional[str] = Field(default=None, max_length=255)
    consumptions: Optional[List[ProductionConsumptionCreate]] = None
    outputs: Optional[List[ProductionOutputCreate]] = None

    @field_validator("consumptions")
    @classmethod
    def validate_consumptions(cls, value):
        if value is not None and len(value) == 0:
            raise ValueError("Si envía consumos, debe incluir al menos uno.")
        return value

    @field_validator("outputs")
    @classmethod
    def validate_outputs(cls, value):
        if value is not None and len(value) == 0:
            raise ValueError("Si envía salidas, debe incluir al menos una.")
        return value


class ProductionResponse(BaseModel):
    id: int
    user_sucursal_id: int
    production_date: datetime
    notes: Optional[str] = None
    created_at: datetime
    consumptions: List[ProductionConsumptionResponse] = []
    outputs: List[ProductionOutputResponse] = []

    model_config = {"from_attributes": True}


class ProductionReportRow(BaseModel):
    id: int
    date: date
    product: str
    quantity: float
    person: str


class ProductionReportSummaryRow(BaseModel):
    product_id: int
    product: str
    total_quantity: float
    batches: int


class ProductionDailyRow(BaseModel):
    id: int
    date: datetime
    consumptions_count: int
    outputs_count: int
    person: str