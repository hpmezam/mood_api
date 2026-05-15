from typing import Optional

from sqlmodel import Session, select

from app.models.person import Person
from app.schemas.person import PersonCreate, PersonUpdate

class PersonRepository:
    """
    Repositorio de acceso a datos para la entidad Person.

    Responsabilidad:
    - Interactuar directamente con la base de datos
    - Ejecutar operaciones CRUD básicas
    - NO contiene reglas de negocio

    Notas de diseño:
    - Este repositorio asume que las validaciones ya fueron
      realizadas en la capa de Service
    - No lanza excepciones de negocio
    """
    
    def __init__(self, db: Session):
        """
        Inicializa el repositorio con una sesión de base de datos.

        Args:
            db (Session): sesión activa de SQLModel
        """
        self.db = db
        
    # ------------------------------------------------------------------
    # Crear persona
    # ------------------------------------------------------------------
    def create(self, data: PersonCreate) -> Person:
        """
        Persiste una nueva persona en la base de datos.

        Args:
            data (PersonCreate): datos de la persona

        Returns:
            Person: persona creada
        """
        person = Person(**data.model_dump(exclude_unset=True))
        self.db.add(person)
        self.db.commit()
        self.db.refresh(person)
        return person
    
    # ------------------------------------------------------------------
    # Listar todas las personas
    # ------------------------------------------------------------------
    def list_all(self) -> list[Person]:
        """
        Retorna todas las personas registradas.

        Returns:
            list[Person]: lista completa de personas
        """
        return list(self.db.exec(select(Person)).all())
    
    # ------------------------------------------------------------------
    # Listar personas activas
    # ------------------------------------------------------------------
    def list_enabled(self) -> list[Person]:
        """
        Retorna únicamente las personas activas.

        Returns:
            list[Person]: personas con is_active = True
        """
        return list(
            self.db.exec(
                select(Person).where(Person.is_active == True)
            ).all()
        )
    def list_enabled_no_user(self) -> list[Person]:
        """
        Retorna únicamente las personas activas que no tienen un usuario asignado.

        Returns:
            list[Person]: personas activas sin usuario
        """
        return list(
            self.db.exec(
                select(Person).where(Person.is_active == True, Person.users == None)
            ).all()
        )

    # ------------------------------------------------------------------
    # Obtener persona por ID
    # ------------------------------------------------------------------
    def get(self, id: int) -> Optional[Person]:
        """
        Obtiene una persona por su ID.

        Args:
            id (int): ID de la persona

        Returns:
            Optional[Person]: persona encontrada o None
        """
        return self.db.get(Person, id)

    
    # ------------------------------------------------------------------
    # Actualizar persona
    # ------------------------------------------------------------------
    def update(self, id: int, data: PersonUpdate) -> Optional[Person]:
        """
        Actualiza los campos de una persona existente.

        Solo se actualizan los campos enviados (partial update).

        Args:
            id (int): ID de la persona
            data (PersonUpdate): datos a actualizar

        Returns:
            Optional[Person]: persona actualizada o None si no existe
        """
        person = self.get(id)
        if not person:
            return None

        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(person, key, value)

        self.db.add(person)
        self.db.commit()
        self.db.refresh(person)
        return person

    # ------------------------------------------------------------------
    # Eliminar persona
    # ------------------------------------------------------------------
    def delete(self, person: Person) -> None:
        """
        Elimina físicamente una persona de la base de datos.

        Nota:
        - Las validaciones deben realizarse en la capa Service

        Args:
            person (Person): instancia de la persona a eliminar
        """
        self.db.delete(person)
        self.db.commit()

    # ------------------------------------------------------------------
    # Desactivar persona
    # ------------------------------------------------------------------
    def deactivate(self, id: int) -> bool:
        """
        Desactiva una persona (borrado lógico).

        Args:
            id (int): ID de la persona

        Returns:
            bool: True si se desactivó, False si no existe
        """
        person = self.get(id)
        if not person:
            return False

        person.is_active = False
        self.db.add(person)
        self.db.commit()
        return True

    # ------------------------------------------------------------------
    # Alternar estado activo/inactivo
    # ------------------------------------------------------------------
    def toggle_person_status(self, person: Person) -> None:
        """
        Alterna el estado activo/inactivo de una persona.

        Args:
            person (Person): instancia de la persona
        """
        person.is_active = not person.is_active
        self.db.commit()
        self.db.refresh(person)