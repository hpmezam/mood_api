# app/utils/security.py
from passlib.context import CryptContext

pwd_context = CryptContext(
    schemes =  ["bcrypt"],
    deprecated = "auto"
)

def hash_password(password: str) -> str:
    """
    Genera un hash seguro para una contraseña en texto plano.
    """
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verifica si una constraseña coincide con su hash.
    """
    return pwd_context.verify(plain_password, hashed_password)