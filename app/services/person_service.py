from sqlmodel import Session, select
from sqlalchemy.exc import IntegrityError

from app.repositories.person_repository import PersonRepository
from app.schemas.person import PersonCreate, PersonUpdate
from app.models.person import Person

class PersonService:
    """
    Servicio de negocio para la gestión de Personas.

    Este servicio centraliza todas las reglas de negocio relacionadas con
    personas (proveedores, usuarios).

    Responsabilidades:
    - Validar datos antes de persistirlos
    - Garantizar unicidad de document_id y email
    - Controlar eliminación segura de registros
    - Permitir activación/desactivación lógica

    Decisiones de diseño:
    - Las validaciones se realizan aquí y no en el router
    - No se permite eliminar personas con usuarios asociados
    - Se prioriza el borrado lógico para mantener integridad histórica
    """
    
    def __init__(self, db: Session):
        """
        Inicializa el servicio con una sesión de base de datos.
        
        Args:
            db (Session): sesión activa de SQLModel
        """
        self.repository = PersonRepository(db)
    
    # ------------------------------------------------------------------
    # Crear persona
    # ------------------------------------------------------------------
    def create_person(self, data:PersonCreate) -> Person:
        """
        Crea una nueva persona aplicando reglas de negocio.

        Reglas:
        - El document_id debe tener entre 10 y 13 caracteres
        - El document_id debe ser único
        - El email debe ser único si está definido
        
        Args:
            data (PersonCreate): datos de la persona a crear
            
        Returns:
            Person: persona creada
            
        Raises:
            ValueError: si alguna validación falla o hay conflicto de datos
        """
        # Validar longitud del documento
        if not (10 <= len(data.document_id) <= 13):
            raise ValueError("document_id debe tener entre 10 y 13 caracteres")
        
        # Validar email único (si existe)
        if data.email:
            existing_email = self.repository.db.exec(
                select(Person).where(Person.email == data.email)
            ).first()
            if existing_email:
                raise ValueError(f"El email {data.email} ya existe")
        
        # Validar documento único
        existing_doc = self.repository.db.exec(
            select(Person).where(Person.document_id == data.document_id)
        ).first()
        if existing_doc:
            raise ValueError(f"La cédula {data.document_id} ya está registrada")
        
        # Crear entidad
        person = Person(
            first_name=data.first_name,
            last_name=data.last_name,
            document_id=data.document_id,
            email=data.email,
            phone=data.phone
        )
        
        self.repository.db.add(person)
        
        try:
            self.repository.db.commit()
        except IntegrityError as e:
            self.repository.db.rollback()
            raise ValueError(f"Error al crear persona: {str(e)}")

        self.repository.db.refresh(person)
        return person
    
    # ------------------------------------------------------------------
    # Listar personas
    # ------------------------------------------------------------------    
    def list_persons(self) -> list[Person]:
        """
        Retorna la lista completa de personas.
        
        Returns.
            list[Person]: personas registradas
        """
        return self.repository.list_all()
    
    def list_persons_enabled(self) -> list[Person]:
        """
        Retorna únicamente las personas activas.
        
        Returns:
            list[Person]: personas activas
        """
        return self.repository.list_enabled()
    
    def list_persons_enabled_no_user(self) -> list[Person]:
        """
        Retorna únicamente las personas activas que no tienen un usuario asignado.
        
        Returns:
            list[Person]: personas activas sin usuario
        """
        return self.repository.list_enabled_no_user()

    # ------------------------------------------------------------------
    # Obtener persona
    # ------------------------------------------------------------------
    def get_person(self, person_id: int) -> Person | None:
        """
        Obtiene una persona por su ID.
        
        Args:
            person_id (int): ID de la persona
            
        Returns:
            Person | None: persona encontrada o None
        """
        return self.repository.get(person_id)
    
    # ------------------------------------------------------------------
    # Actualizar persona
    # ------------------------------------------------------------------
    def update_person(self, person_id: int, data: PersonUpdate) -> Person | None:
        """
        Actualiza los datos de una persona existente.
        
        Reglas:
        - No permite duplicar document_id
        - No permite duplicar email
        - Solo valida los campos que cambian
        
        Args:
            person_id (int): ID de la persona
            data (PersonUpdate): datos a actualizar
            
        Returns:
            Person | None: persona actualizada
            
        Raises:
            ValueError: si la persona no existe o hay conflicto de datos
        """
        person = self.repository.get(person_id)
        if not person:
            raise ValueError("Persona no encontrada")

        # Validar cambio de documento
        if data.document_id and data.document_id != person.document_id:
            existing_doc = self.repository.db.exec(
                select(Person).where(
                    Person.document_id == data.document_id,
                    Person.id != person_id
                )
            ).first()
            if existing_doc:
                raise ValueError(f"La cédula {data.document_id} ya está registrada")

        # Validar cambio de email
        if data.email and data.email != person.email:
            existing_email = self.repository.db.exec(
                select(Person).where(
                    Person.email == data.email,
                    Person.id != person_id
                )
            ).first()
            if existing_email:
                raise ValueError(f"El email {data.email} ya existe")

        return self.repository.update(person_id, data)

    # ------------------------------------------------------------------
    # Eliminar persona
    # ------------------------------------------------------------------
    def delete_person(self, person_id: int) -> dict:
        """
        Elimina una persona del sistema.
        
        Restricciones:
        - No se permite eliminar personas con usuarios asociados
        - Se recomienda desactivar en lugar de eliminar
        
        Motivo:
        - Evitar pérdida de integridad referencial
        
        Args:
            person_id (int): ID de la persona
            
        Returns:
            dict: mensaje de confirmación
            
        Raises:
         ValueError: si la persona no existe o tiene dependencias
        """
        person = self.repository.get(person_id)
        if not person:
            raise ValueError("La persona no existe")
    
        if person.users and len(person.users) > 0:
            raise ValueError(
                "No se puede eliminar la persona porque tiene usuarios asociados. "
                "Puede desactivarla en su lugar."
            )
    
        full_name = f"{person.first_name} {person.last_name}"
        self.repository.delete(person)
    
        return {
            "message": f"La persona '{full_name}' fue eliminada correctamente"
        }

    # ------------------------------------------------------------------
    # Desactivar persona
    # ------------------------------------------------------------------
    def deactivate_person(self, person_id: int) -> bool:
        """
        Desactiva una persona sin eliminarla.

        Uso:
        - Cuando no se desea permitir operaciones futuras
        - Mantiene integridad histórica

        Args:
            person_id (int): ID de la persona

        Returns:
            bool: estado final

        Raises:
            ValueError: si la persona no existe
        """
        person = self.repository.get(person_id)
        if not person:
            raise ValueError("Persona no encontrada")

        return self.repository.deactivate(person_id)
    
    # ------------------------------------------------------------------
    # Activar / Desactivar persona
    # ------------------------------------------------------------------
    def toggle_person_status(self, person_id: int) -> bool:
        """
        Alterna el estado activo/inactivo de una persona.

        Uso:
        - Deshabilitar personas sin eliminar registros
        - Mantener trazabilidad histórica

        Args:
            person_id (int): ID de la persona

        Returns:
            bool: estado final de la persona

        Raises:
            ValueError: si la persona no existe
        """
        person = self.repository.get(person_id)
        if not person:
            raise ValueError("Persona no encontrada")

        self.repository.toggle_person_status(person)
        return person.is_active