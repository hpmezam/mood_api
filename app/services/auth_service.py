# app/services/auth.py
from sqlmodel import Session
from fastapi import HTTPException, status
from app.utils.security import verify_password
from app.repositories.user_repository import UserRepository
from app.repositories.user_sucursal_repository import UserSucursalRepository

class AuthService:
    def __init__(self, db: Session):
         self.u_repo = UserRepository(db)
         self.us_repo = UserSucursalRepository(db)
         
    def login(self, username: str, password: str, sucursal_id: int | None = None):
        user = self.u_repo.get_by_username(username)
        if not user or not verify_password(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Usuario o contraseña invalida"
            )
            
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Usuario inactivo"
            )
            
        if user.is_superadmin:
            return user
        
        if sucursal_id:
            if not self.us_repo.get_by_user_and_sucursal(user.id, sucursal_id): # type: ignore
                raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No perteneces a esta sucursal"
            )
        
        return user
    
    def user_has_sucursal(self, id: int, sucursal_id: int) -> bool:
        return self.us_repo.exists_user_sucursal(id, sucursal_id)