from datetime import datetime, timezone
from typing import Optional
from sqlmodel import Session, select
from app.repositories.user_repository import UserRepository
from app.repositories.person_repository import PersonRepository
from app.schemas.user import UserCreate, UserUpdate, UserRead
from app.models.user import User
from app.models.person import Person
from sqlalchemy.exc import IntegrityError
from passlib.context import CryptContext

from app.utils.security import hash_password

class UserService:
    """
    Lógica de negocio de User.
    Aquí podemos agregar reglas, validaciones y auditoría.
    """
    
    def __init__(self, db: Session):
        self.repository = UserRepository(db)
        self.p_repo = PersonRepository(db)
    
    # Servicio para crear un usuario       
    def create_user(self, data: UserCreate) -> User:

        person = self.p_repo.get(data.person_id) # type: ignore
        if not person:
            raise ValueError(f"La persona con ID {data.person_id} no existe")

        if not person.is_active:
            raise ValueError(f"La persona con ID {data.person_id} está inactiva")

        if self.repository.get_by_username(data.username):
            raise ValueError(f"El nombre de usuario {data.username} ya existe")

        if self.repository.get_by_person_id(data.person_id):
            raise ValueError(f"La persona con ID {data.person_id} ya tiene un usuario asociado")

        user = User(
            username=data.username,
            person_id=data.person_id,
            hashed_password=hash_password(data.password)
        )

        return self.repository.save(user)
# Servicio para obtener un usuario por ID   
    def get_user(self, user_id: int) -> User | None:
        return self.repository.get(user_id)
# Servicio para listar todos los usuarios       
    def list_users(self) -> list[User]:
        return self.repository.list_all()
# Servicio para actualizar un usuario
    def update_user(self, user_id: int, data: UserUpdate) -> User | None:
        data_dict = data.model_dump(exclude_unset=True)
        if "password" in data_dict:
            data_dict["hashed_password"] = hash_password(data_dict.pop("password"))
        #validar que el nuevo username no exista en otro usuario
        if "username" in data_dict:
            print("Validando username...")
            existing_user = self.repository.db.exec(
                select(User).where(User.username == data_dict["username"])
            ).first()
            print(f"Usuario existente: {existing_user}")
            if existing_user and existing_user.id != user_id:
                raise ValueError(f"El nombre de usuario {data_dict['username']} ya existe")
        return self.repository.update(user_id, data_dict)
    def update_user_sucursal_profile(self, user_id: int, username: str):
        user = self.repository.get(user_id)
        if user:
            #validar que el nuevo username no exista en otro usuario
            existing_user = self.repository.db.exec(
                select(User).where(User.username == username)
            ).first()
            if existing_user and existing_user.id != user_id:
                raise ValueError(f"El nombre de usuario {username} ya está en uso por otro usuario")
            user.username = username
            self.repository.db.add(user)
            self.repository.db.commit()

           
#   Servicio para eliminar un usuario
    def delete_user(self, user_id: int) -> bool:
        return self.repository.delete(user_id)
# Servicio para activar un usuario
    def activate_user(self, user_id: int) -> User | None:
        user=self.repository.get(user_id)
        if not user:
            raise ValueError("Usuario no encontrado")
        if user.is_active:
            raise ValueError("El usuario ya está activo")   
        return self.repository.activate_user(user_id)
# Servicio para desactivar un usuario 
    def deactivate_user(self, user_id: int) -> User | None:
        user=self.repository.get(user_id)
        if not user:
            raise ValueError("Usuario no encontrado")
        if not user.is_active:
            raise ValueError("El usuario ya está inactivo")
        return self.repository.deactivate_user(user_id)
# Servicio para alternar el estado activo/inactivo de un usuario
    def toggle_user_status(self, user_id: int) -> User | None:
        user= self.repository.get(user_id)
        if not user:
            raise ValueError("Usuario no encontrado")
        return self.repository.toggle_active(user)
    