from sqlmodel import Session
from decimal import Decimal

from app.models.supplier_product_presentation import SupplierProductPresentation
from app.models.supplier_product_presentation_component import SupplierProductPresentationComponent
from app.repositories.supplier_product_presentation_repository import (
    SupplierProductPresentationRepository,
)
from app.repositories.supplier_repository import SupplierRepository
from app.repositories.product_presentation_repository import ProductPresentationRepository
from app.schemas.supplier_product_presentation import (
    SupplierProductPresentationCreate,
    SupplierProductPresentationUpdate,
    SupplierProductPresentationOption,
    SupplierProductPresentationOptionComponent
)


class SupplierProductPresentationService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = SupplierProductPresentationRepository(db)
        self.supplier_repo = SupplierRepository(db)
        self.pp_repo = ProductPresentationRepository(db)
        
    def create(self, data: SupplierProductPresentationCreate) -> SupplierProductPresentation:
        supplier = self.supplier_repo.get(data.supplier_id)
        if not supplier:
            raise ValueError("El proveedor no existe")

        if data.is_mixed:
            if data.product_presentation_id is not None:
                raise ValueError("Un producto mixto no debe tener product_presentation_id")

            if not data.components:
                raise ValueError("Un producto mixto debe tener componentes")
            
            component_tax_rates: set[Decimal] = set()
            
            for comp in data.components:
                product_presentation = self.pp_repo.get(comp.product_presentation_id)
                if not product_presentation:
                    raise ValueError(
                        f"La presentación componente con id {comp.product_presentation_id} no existe"
                    )
                    
                component_tax_rates.add(Decimal(str(product_presentation.tax_rate)))
                
            if len(component_tax_rates) > 1:
                raise ValueError(
                    "No se puede crear un producto mixto con componentes de distinta tarifa de IVA"
                )
                
            mixed_tax_rate = next(iter(component_tax_rates))

            obj = SupplierProductPresentation(
                supplier_id=data.supplier_id,
                product_presentation_id=None,
                supplier_product_code=data.supplier_product_code,
                supplier_product_name=data.supplier_product_name,
                last_cost_without_tax=data.last_cost_without_tax,
                tax_rate=mixed_tax_rate,
                is_mixed=True,
                is_active=True,
            )

            self.repo.add(obj)
            self.db.flush()

            for comp in data.components:
                product_presentation = self.pp_repo.get(comp.product_presentation_id)
                if not product_presentation:
                    raise ValueError(
                        f"La presentación componente con id {comp.product_presentation_id} no existe"
                    )

                component = SupplierProductPresentationComponent(
                    supplier_product_presentation_id=obj.id,
                    product_presentation_id=comp.product_presentation_id,
                    component_quantity=comp.component_quantity,
                )
                self.db.add(component)

            self.db.commit()
            self.db.refresh(obj)
            return self.repo.get(obj.id)

        # Caso normal
        if data.product_presentation_id is None:
            raise ValueError("Debe enviar product_presentation_id para una asignación normal")

        if data.components:
            raise ValueError("Una asignación normal no debe tener componentes")

        product_presentation = self.pp_repo.get(data.product_presentation_id)
        if not product_presentation:
            raise ValueError("La presentación no existe")

        existing = self.repo.get_simple_by_unique(
            supplier_id=data.supplier_id,
            product_presentation_id=data.product_presentation_id,
        )
        if existing:
            raise ValueError("Ya existe una asignación para ese proveedor y presentación")

        obj = SupplierProductPresentation(
            supplier_id=data.supplier_id,
            product_presentation_id=data.product_presentation_id,
            supplier_product_code=data.supplier_product_code,
            supplier_product_name=data.supplier_product_name,
            last_cost_without_tax=data.last_cost_without_tax,
            tax_rate=Decimal(str(product_presentation.tax_rate)),
            is_mixed=False,
            is_active=True,
        )

        self.repo.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return self.repo.get(obj.id)

    def get(self, spp_id: int) -> SupplierProductPresentation | None:
        return self.repo.get(spp_id)

    def list_all(self) -> list[SupplierProductPresentation]:
        return self.repo.list_all()

    def list_by_supplier(
        self,
        supplier_id: int,
        only_active: bool = False
    ) -> list[SupplierProductPresentation]:
        supplier = self.supplier_repo.get(supplier_id)
        if not supplier:
            raise ValueError("Proveedor no existe")

        return self.repo.list_by_supplier(
            supplier_id=supplier_id,
            only_active=only_active
        )

    def update(
        self,
        spp_id: int,
        data: SupplierProductPresentationUpdate
    ) -> SupplierProductPresentation:
        obj = self.repo.get(spp_id)
        if not obj:
            raise ValueError("Asociación proveedor-presentación no encontrada")

        update_data = data.model_dump(exclude_unset=True)

        components_data = update_data.pop("components", None)
        is_mixed = update_data.get("is_mixed", obj.is_mixed)
        product_presentation_id = update_data.get(
            "product_presentation_id",
            obj.product_presentation_id,
        )

        # actualizar solo campos simples
        for field, value in update_data.items():
            setattr(obj, field, value)

        if is_mixed:
            if product_presentation_id is not None:
                raise ValueError("Un producto mixto no debe tener product_presentation_id")

            if components_data is None:
                components_data = [
                    {
                        "product_presentation_id": c.product_presentation_id,
                        "component_quantity": c.component_quantity,
                    }
                    for c in (obj.components or [])
                ]

            if not components_data:
                raise ValueError("Un producto mixto debe tener componentes")

            component_tax_rates: set[Decimal] = set()
            validated_components = []

            for comp in components_data:
                pp_id = comp["product_presentation_id"]
                qty = comp["component_quantity"]

                product_presentation = self.pp_repo.get(pp_id)
                if not product_presentation:
                    raise ValueError(
                        f"La presentación componente con id {pp_id} no existe"
                    )

                component_tax_rates.add(Decimal(str(product_presentation.tax_rate)))
                validated_components.append(
                    {
                        "product_presentation_id": pp_id,
                        "component_quantity": qty,
                    }
                )

            if len(component_tax_rates) > 1:
                raise ValueError(
                    "No se puede crear un producto mixto con componentes de distinta tarifa de IVA"
                )

            mixed_tax_rate = next(iter(component_tax_rates))

            obj.is_mixed = True
            obj.product_presentation_id = None
            obj.tax_rate = mixed_tax_rate

            # borrar componentes actuales
            for current in list(obj.components or []):
                self.db.delete(current)

            # limpiar relación en memoria
            obj.components = []
            self.db.flush()

            # insertar componentes nuevos
            for comp in validated_components:
                new_component = SupplierProductPresentationComponent(
                    supplier_product_presentation_id=obj.id,
                    product_presentation_id=comp["product_presentation_id"],
                    component_quantity=comp["component_quantity"],
                )
                self.db.add(new_component)

        else:
            if product_presentation_id is None:
                raise ValueError("Debe enviar product_presentation_id para una asignación normal")

            if components_data:
                raise ValueError("Una asignación normal no debe tener componentes")

            product_presentation = self.pp_repo.get(product_presentation_id)
            if not product_presentation:
                raise ValueError("La presentación no existe")

            existing = self.repo.get_simple_by_unique(
                supplier_id=obj.supplier_id,
                product_presentation_id=product_presentation_id,
            )
            if existing and existing.id != obj.id:
                raise ValueError("Ya existe una asignación para ese proveedor y presentación")

            obj.is_mixed = False
            obj.product_presentation_id = product_presentation_id
            obj.tax_rate = Decimal(str(product_presentation.tax_rate))

            # limpiar componentes si existían
            for current in list(obj.components or []):
                self.db.delete(current)

            obj.components = []
            self.db.flush()

        self.db.commit()
        self.db.refresh(obj)

        updated = self.repo.get(obj.id)  # type: ignore
        if not updated:
            raise ValueError("Se actualizó el registro pero no se pudo recuperar")

        return updated

    def deactivate(self, spp_id: int) -> SupplierProductPresentation:
        obj = self.repo.get(spp_id)
        if not obj:
            raise ValueError("Asociación proveedor-presentación no encontrada")

        if not obj.is_active:
            raise ValueError("La asociación ya está inactiva")

        obj.is_active = False
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)

        updated = self.repo.get(obj.id)  # type: ignore
        if not updated:
            raise ValueError("Se desactivó el registro pero no se pudo recuperar")

        return updated

    def activate(self, spp_id: int) -> SupplierProductPresentation:
        obj = self.repo.get(spp_id)
        if not obj:
            raise ValueError("Asociación proveedor-presentación no encontrada")

        supplier = self.supplier_repo.get(obj.supplier_id)
        if not supplier:
            raise ValueError("Proveedor no existe")
        if hasattr(supplier, "is_active") and not supplier.is_active:
            raise ValueError("No se puede activar porque el proveedor está inactivo")

        presentation = self.presentation_repo.get(obj.product_presentation_id)
        if not presentation:
            raise ValueError("La presentación no existe")
        if hasattr(presentation, "is_active") and not presentation.is_active:
            raise ValueError("No se puede activar porque la presentación está inactiva")
        if hasattr(presentation, "use_for_purchase") and not presentation.use_for_purchase:
            raise ValueError("No se puede activar porque la presentación no está habilitada para compras")

        if obj.is_active:
            raise ValueError("La asociación ya está activa")

        obj.is_active = True
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)

        updated = self.repo.get(obj.id)  # type: ignore
        if not updated:
            raise ValueError("Se activó el registro pero no se pudo recuperar")

        return updated

    def list_purchase_options_by_supplier(
        self,
        supplier_id: int
    ) -> list[SupplierProductPresentationOption]:
        supplier = self.supplier_repo.get(supplier_id)
        if not supplier:
            raise ValueError("Proveedor no existe")
        if hasattr(supplier, "is_active") and not supplier.is_active:
            raise ValueError("Proveedor inactivo")

        rows = self.repo.list_purchase_options_by_supplier(supplier_id)

        result: list[SupplierProductPresentationOption] = []

        for row in rows:
            if row.is_mixed:
                components_result: list[SupplierProductPresentationOptionComponent] = []

                for comp in row.components:
                    pp = comp.product_presentation
                    if not pp:
                        continue
                    product = pp.product
                    if not product:
                        continue

                    if hasattr(pp, "is_active") and not pp.is_active:
                        continue
                    if hasattr(pp, "use_for_purchase") and not pp.use_for_purchase:
                        continue
                    if hasattr(product, "is_active") and not product.is_active:
                        continue

                    components_result.append(
                        SupplierProductPresentationOptionComponent(
                            product_presentation_id=pp.id,  # type: ignore
                            product_id=product.id,  # type: ignore
                            product_name=product.name,
                            presentation_name=pp.name,
                            conversion_factor=pp.conversion_factor,
                            component_quantity=comp.component_quantity,
                        )
                    )

                if not components_result:
                    continue

                result.append(
                    SupplierProductPresentationOption(
                        id=row.id,  # type: ignore
                        supplier_id=row.supplier_id,
                        product_presentation_id=None,
                        product_id=None,
                        product_name=None,
                        presentation_name=None,
                        conversion_factor=None,
                        supplier_product_code=row.supplier_product_code,
                        supplier_product_name=row.supplier_product_name,
                        last_cost_without_tax=row.last_cost_without_tax,
                        tax_rate=row.tax_rate,
                        is_mixed=True,
                        components=components_result,
                    )
                )
                continue

            pp = row.product_presentation
            if not pp:
                continue
            product = pp.product
            if not product:
                continue

            if hasattr(pp, "is_active") and not pp.is_active:
                continue
            if hasattr(pp, "use_for_purchase") and not pp.use_for_purchase:
                continue
            if hasattr(product, "is_active") and not product.is_active:
                continue

            result.append(
                SupplierProductPresentationOption(
                    id=row.id,  # type: ignore
                    supplier_id=row.supplier_id,
                    product_presentation_id=pp.id,  # type: ignore
                    product_id=product.id,  # type: ignore
                    product_name=product.name,
                    presentation_name=pp.name,
                    conversion_factor=pp.conversion_factor,
                    supplier_product_code=row.supplier_product_code,
                    supplier_product_name=row.supplier_product_name,
                    last_cost_without_tax=row.last_cost_without_tax,
                    tax_rate=row.tax_rate,
                    is_mixed=False,
                    components=[],
                )
            )

        return result
    
    def delete(self, spp_id: int) -> dict:
        """
        Elimina una asociación proveedor-presentación.
    
        Reglas:
        - Debe existir.
        - No se puede eliminar si está asociada a compras.
        - Si tiene componentes, se eliminan automáticamente.
        """
        obj = self.repo.get(spp_id)
        if not obj:
            raise ValueError("Asociación proveedor-presentación no encontrada")
    
        if self.repo.has_purchase_items(spp_id):
            raise ValueError(
                "No se puede eliminar la asociación porque está vinculada a compras."
            )
    
        name = obj.supplier_product_name or obj.supplier_product_code or f"ID {obj.id}"
    
        # eliminar hijos primero
        self.repo.delete_components_by_spp_id(spp_id)
    
        # eliminar padre
        self.repo.delete(obj)
    
        return {
            "message": f"La asociación {name} ha sido eliminada"
        }