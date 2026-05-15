# app/schemas/auth.py
from pydantic  import BaseModel

class LoginRequest(BaseModel):
    username: str
    password: str
    sucursal_id: int | None = None
    
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"