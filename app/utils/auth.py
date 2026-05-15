# app/utils/auth.py

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlmodel import Session

from app.db.session import get_db
from app.repositories.user_repository import UserRepository
from app.repositories.sucursal_repository import SucursalRepository
from app.repositories.person_repository import PersonRepository
from app.services.auth_context_service import AuthContextService
from app.utils.jwt import decode_token

security = HTTPBearer()

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    token = credentials.credentials
    payload = decode_token(token)

    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado"
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token sin usuario"
        )

    u_repo = UserRepository(db)
    user = u_repo.get(int(user_id))

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario inválido"
        )

    full_name = None
    if user.person_id:
        p_repo = PersonRepository(db)
        person = p_repo.get(int(user.person_id))
        if person:
            full_name = f"{person.first_name} {person.last_name}".strip()
    
    # user_safe = {
    #      "id": user.id,
    #     "username": user.username,
    #     "is_superadmin": user.is_superadmin,
    #     "is_active": user.is_active,
    #     "person_id": user.person_id,
    #     "full_name": full_name,
    #     "created_at": user.created_at
    # }
    
    # SUPERADMIN
    if user.is_superadmin:
        return {
            "user": user,
            "context": {
                "is_superadmin": True,
                "permissions": ["*"]
            }
        }

    # USUARIO NORMAL
    sucursal_id = payload.get("sucursal_id")
    if not sucursal_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token sin sucursal"
        )

    s_repo = SucursalRepository(db)
    sucursal = s_repo.get(int(sucursal_id))

    if not sucursal or not sucursal.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sucursal inválida"
        )

    # AQUÍ ESTÁ LO IMPORTANTE
    context_service = AuthContextService(db)

    context = context_service.build_context(
        user_id=int(user_id),
        sucursal_id=int(sucursal_id) if sucursal_id else None
    )

    return {
        "user": user,
        "context": context
    }
    # return {
    #     "user": user_safe,
    #     "context": context
    # }
