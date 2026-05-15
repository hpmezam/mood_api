from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session
from typing import List

from app.schemas.person import PersonCreate, PersonRead, PersonUpdate
from app.services.person_service import PersonService
from app.db.session import get_db
from app.utils.auth import get_current_user

router = APIRouter(
    prefix="/persons", 
    tags=["Persons"], 
    dependencies=[Depends(get_current_user)]
)

# ------------------------------------------------------------------
# Crear persona
# ------------------------------------------------------------------
@router.post("/", response_model=PersonRead)
def create_person(person: PersonCreate, db: Session = Depends(get_db)):
    """
    Crea una persona en el sistema.
    
    Uso:
    - Se utiliza para registrar proveedores, usuarios.
    
    Validaciones:
    - No permite documentos duplicados.
    - Verifica reglas básicas del negocio.
    
    Respuestas:
    - 200: Persona creada exitosamente
    - 400: Datos inválidos
    """
    service = PersonService(db)
    try:
        return service.create_person(person)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

# ------------------------------------------------------------------
# Listar personas
# ------------------------------------------------------------------
@router.get("/", response_model=List[PersonRead])
def list_persons(db: Session = Depends(get_db)):
    """
    Retorna la lista completa de personas registradas.
    
    Uso:
    - Pantallas administrativas
    - Selección de personas en formularios
    """
    service = PersonService(db)
    return service.list_persons()

# ------------------------------------------------------------------
# Listar personas activas
# ------------------------------------------------------------------
@router.get("/enabled", response_model=List[PersonRead])
def list_active_persons(db: Session = Depends(get_db)):
    """
    Retorna únicamente las personas activas.
    
    Uso:
    - Listas desplegables
    - Operaciones donde solo se permiten personas habilitadas
    """
    service = PersonService(db)
    return service.list_persons_enabled()
#Lstar personas activas y que no tengan asignado usuario
@router.get("/enabled-no-user", response_model=List[PersonRead])
def list_active_persons_no_user(db: Session = Depends(get_db)):
    """
    Retorna únicamente las personas activas que no tengan un usuario asignado.
    
    Uso:
    - Listas desplegables para asignar usuarios a personas
    - Operaciones donde solo se permiten personas habilitadas sin usuario
    """
    service = PersonService(db)
    return service.list_persons_enabled_no_user()

# ------------------------------------------------------------------
# Obtener persona por ID
# ------------------------------------------------------------------
@router.get("/{id}", response_model=PersonRead)
def get_person(id: int, db: Session = Depends(get_db)):
    """
    Obtiene el detalle de una persona específica.
    
    Parámetros:
    - person_id: ID de la persona
    
    Respuestas:
    - 200: Persona encontrada
    - 404: Persona no encontrada
    """
    service = PersonService(db)
    result = service.get_person(id)
    if not result:
        raise HTTPException(status_code=404, detail="Persona no encontrada")
    return result

# ------------------------------------------------------------------
# Actualizar persona
# ------------------------------------------------------------------
@router.put("/{id}", response_model=PersonRead)
def update_person(id: int, person: PersonUpdate, db: Session = Depends(get_db)):
    """
    Actualiza los datos de una persona existente.
    
    Uso:
    - Edición de información personal
    
    Respuestas:
    - 200: Persona actualizada
    - 404: Persona no encontrada
    - 409: Conflicto por reglas de negocio
    """
    service = PersonService(db)
    try:
        result = service.update_person(id, person)
        if not result:
            raise HTTPException(status_code=404, detail="Persona no encontrada")
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )
        
# ------------------------------------------------------------------
# Eliminar persona
# ------------------------------------------------------------------
@router.delete("/{id}", status_code=status.HTTP_200_OK)
def delete_person(id: int, db: Session = Depends(get_db)):
    """
    Elimina una persona del sistema.
    
    Nota:
    - Esta acción puede ser un borrado lógico según la implementación.
    
    Respuestas:
    - 200: Persona eliminada
    - 400: No se puede eliminar por reglas de negocio
    """
    service = PersonService(db)
    try:
        return service.delete_person(id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
        
# ------------------------------------------------------------------
# Activar / Desactivar persona
# ------------------------------------------------------------------
@router.patch("/{id}/toggle-status")
def toggle_person_status(id: int, db: Session = Depends(get_db)):
    """
    Alterna el estado activo/inactivo de una persona.
    
    Uso:
    - Deshabilitar personas sin eliminar registros históricos.
    
    Respuestas:
    - 200: Estado actualizado
    - 404: Persona no encontrada
    """
    service = PersonService(db)
    try:
        is_active = service.toggle_person_status(id)
        return {
            "message": "El estado de la PERSONA ha sido actualizado exitosamente",
            "is_active": is_active
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )