from datetime import date, datetime, time
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import selectinload
from sqlmodel import Session, select

from app.models.person import Person
from app.models.product import Product
from app.models.production import Production
from app.models.production_consumption import ProductionConsumption
from app.models.production_output import ProductionOutput
from app.models.user import User
from app.models.user_sucursal import UserSucursal


class ProductionRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, production: Production) -> Production:
        self.db.add(production)
        self.db.commit()
        self.db.refresh(production)
        return self.get(production.id)  # type: ignore

    def get(self, production_id: int) -> Optional[Production]:
        stmt = (
            select(Production)
            .options(
                selectinload(Production.user_sucursal).selectinload(UserSucursal.user),
                selectinload(Production.consumptions).selectinload(ProductionConsumption.product),
                selectinload(Production.outputs).selectinload(ProductionOutput.product),
            )
            .where(Production.id == production_id)
        )
        return self.db.exec(stmt).first()

    def get_all(self, skip: int = 0, limit: int = 100) -> list[Production]:
        stmt = (
            select(Production)
            .options(
                selectinload(Production.user_sucursal).selectinload(UserSucursal.user),
                selectinload(Production.consumptions).selectinload(ProductionConsumption.product),
                selectinload(Production.outputs).selectinload(ProductionOutput.product),
            )
            .order_by(Production.production_date.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.exec(stmt).all())

    def update(self, production: Production) -> Production:
        self.db.add(production)
        self.db.commit()
        self.db.refresh(production)
        return self.get(production.id)  # type: ignore

    def delete(self, production: Production) -> None:
        self.db.delete(production)
        self.db.commit()

    def delete_consumptions(self, production: Production) -> None:
        for item in production.consumptions:
            self.db.delete(item)
        self.db.flush()

    def delete_outputs(self, production: Production) -> None:
        for item in production.outputs:
            self.db.delete(item)
        self.db.flush()

    def get_production_report(
        self,
        sucursal_id: int,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        product_id: Optional[int] = None,
        person_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 50,
    ):
        full_name = func.concat(Person.first_name, " ", Person.last_name)

        stmt = (
            select(
                Production.id,
                Production.production_date,
                Product.name.label("product_name"),
                ProductionOutput.quantity_base.label("quantity"),
                full_name.label("person_name"),
            )
            .join(ProductionOutput, ProductionOutput.production_id == Production.id)
            .join(Product, Product.id == ProductionOutput.product_id)
            .join(UserSucursal, UserSucursal.id == Production.user_sucursal_id)
            .join(User, User.id == UserSucursal.user_id)
            .join(Person, Person.id == User.person_id)
            .where(UserSucursal.sucursal_id == sucursal_id)
            .order_by(Production.production_date.desc(), Production.id.desc())
        )

        if date_from:
            stmt = stmt.where(
                Production.production_date >= datetime.combine(date_from, time.min)
            )

        if date_to:
            stmt = stmt.where(
                Production.production_date <= datetime.combine(date_to, time.max)
            )

        if product_id:
            stmt = stmt.where(ProductionOutput.product_id == product_id)

        if person_id:
            stmt = stmt.where(Person.id == person_id)

        stmt = stmt.offset(skip).limit(limit)

        return self.db.exec(stmt).all()

    def summary_by_product(
        self,
        sucursal_id: int,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        product_id: Optional[int] = None,
        person_id: Optional[int] = None,
        limit: int = 50,
    ):
        stmt = (
            select(
                Product.id,
                Product.name,
                func.sum(ProductionOutput.quantity_base).label("total_quantity"),
                func.count(func.distinct(Production.id)).label("batches"),
            )
            .join(ProductionOutput, ProductionOutput.product_id == Product.id)
            .join(Production, Production.id == ProductionOutput.production_id)
            .join(UserSucursal, UserSucursal.id == Production.user_sucursal_id)
            .join(User, User.id == UserSucursal.user_id)
            .join(Person, Person.id == User.person_id)
            .where(UserSucursal.sucursal_id == sucursal_id)
            .group_by(Product.id, Product.name)
            .order_by(func.sum(ProductionOutput.quantity_base).desc())
            .limit(limit)
        )

        if date_from:
            stmt = stmt.where(
                Production.production_date >= datetime.combine(date_from, time.min)
            )

        if date_to:
            stmt = stmt.where(
                Production.production_date <= datetime.combine(date_to, time.max)
            )

        if product_id:
            stmt = stmt.where(Product.id == product_id)

        if person_id:
            stmt = stmt.where(Person.id == person_id)

        return self.db.exec(stmt).all()
    
    def get_daily_summary(
            self,
            sucursal_id: int,
            target_date: Optional[date] = None,
            person_id: Optional[int] = None,
            skip: int = 0,
            limit: int = 50,
        ):
            full_name = func.concat(Person.first_name, " ", Person.last_name)

            consumptions_count_subq = (
                select(
                    ProductionConsumption.production_id.label("production_id"),
                    func.count(ProductionConsumption.id).label("consumptions_count"),
                )
                .group_by(ProductionConsumption.production_id)
                .subquery()
            )

            outputs_count_subq = (
                select(
                    ProductionOutput.production_id.label("production_id"),
                    func.count(ProductionOutput.id).label("outputs_count"),
                )
                .group_by(ProductionOutput.production_id)
                .subquery()
            )

            stmt = (
                select(
                    Production.id,
                    Production.production_date,
                    func.coalesce(consumptions_count_subq.c.consumptions_count, 0).label("consumptions_count"),
                    func.coalesce(outputs_count_subq.c.outputs_count, 0).label("outputs_count"),
                    full_name.label("person_name"),
                )
                .join(UserSucursal, UserSucursal.id == Production.user_sucursal_id)
                .join(User, User.id == UserSucursal.user_id)
                .join(Person, Person.id == User.person_id)
                .outerjoin(
                    consumptions_count_subq,
                    consumptions_count_subq.c.production_id == Production.id,
                )
                .outerjoin(
                    outputs_count_subq,
                    outputs_count_subq.c.production_id == Production.id,
                )
                .where(UserSucursal.sucursal_id == sucursal_id)
                .order_by(Production.production_date.desc(), Production.id.desc())
                .offset(skip)
                .limit(limit)
            )

            if target_date:
                stmt = stmt.where(
                    Production.production_date >= datetime.combine(target_date, time.min),
                    Production.production_date <= datetime.combine(target_date, time.max),
                )

            if person_id:
                stmt = stmt.where(Person.id == person_id)

            return self.db.exec(stmt).all()