# app/api/routes/auth.py
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.schemas.auth import LoginRequest
from app.services.auth_service import AuthService

from app.db.session import get_db
from app.utils.jwt import create_access_token
from app.utils.auth import get_current_user

router = APIRouter(
    prefix = "/auth",
    tags = ["Auth"]
)

@router.post("/login")
def login(data: LoginRequest, db: Session = Depends(get_db)):
    service = AuthService(db)
    user = service.login(data.username, data.password)

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Usuario inactivo"
        )

    # SUPERADMIN
    if user.is_superadmin:
        token_payload = {
            "sub": str(user.id),
            "is_superadmin": True
        }

    # USUARIO NORMAL
    else:
        if not data.sucursal_id:
            raise HTTPException(400, "Debe proporcionar sucursal")

        if not service.user_has_sucursal(user.id, data.sucursal_id): #type: ignore
            raise HTTPException(403, "No pertenece a esta sucursal")

        token_payload = {
            "sub": str(user.id),
            "sucursal_id": data.sucursal_id
        }

    token = create_access_token(token_payload)

    return {
        "access_token": token,
        "token_type": "bearer"
    }
    
@router.get("/me")
def get_me(current_user = Depends(get_current_user)):
    return current_user