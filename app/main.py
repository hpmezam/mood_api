from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from sqlmodel import Session

# Crear tablas primero
from app.db import base
from app.db.session import init_db, engine
from app.db.seed_data import create_superadmin

from app.api.routes import (
    auth,
    person,
    product,
    product_presentation,
    production,
    purchase,
    report,
    sale,
    stock_movement,
    supplier,
    supplier_supplier_type,
    supplier_type,
    user,
    role,
    sucursal,
    user_sucursal,
    user_sucursal_role,
    permission,
    role_permission,
    user_sucursal_permission,
    company,
    cash_register,
    inventory_initial_load,
    inventory_initial_load_item,
    product_stock,
    supplier_product_presentation,
    inventory_bucket,
    inventory_metrics,
    cash_register
)

# Lifespan: inicializar DB al arrancar
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # crea todas las tablas
    
    with Session(engine) as session:
        create_superadmin(session)
    yield

app = FastAPI(
    lifespan=lifespan,
    swagger_ui_parameters={"persistAuthorization": True}  # ← AGREGA ESTO
)

origins = [
    # "http://localhost:4200",
    # "https://skxd8ncd-4200.use2.devtunnels.ms"
    "http://192.168.0.112:4200",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth)
app.include_router(cash_register)
app.include_router(inventory_metrics)
app.include_router(person)
app.include_router(user)
app.include_router(role)
app.include_router(sucursal)
app.include_router(user_sucursal)
app.include_router(user_sucursal_role)
app.include_router(permission)
app.include_router(role_permission)     
app.include_router(user_sucursal_permission)
app.include_router(stock_movement)
app.include_router(production)
app.include_router(product)
app.include_router(product_presentation)
app.include_router(sale)   
app.include_router(supplier)
app.include_router(purchase)
app.include_router(report)
app.include_router(company)
app.include_router(supplier_type)
app.include_router(supplier_supplier_type)
app.include_router(cash_register)
app.include_router(inventory_initial_load)
app.include_router(inventory_initial_load_item)
app.include_router(product_stock)
app.include_router(supplier_product_presentation)
app.include_router(inventory_bucket)