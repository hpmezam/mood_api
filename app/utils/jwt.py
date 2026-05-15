# app/utils/jwt.py
from datetime import datetime, timedelta, timezone
from jose import ExpiredSignatureError, JWTError, jwt

SECRET_KEY = "DEEPVISIONH2M"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 180
REFRESH_TOKEN_EXPIRE_DAYS = 7

def _create_token(data: dict, expires_delta: timedelta):
    payload = data.copy()
    expire = datetime.now(timezone.utc) + expires_delta
    payload["exp"] = int(expire.timestamp())
    
    if "sub" in payload:
        payload["sub"] = str(payload["sub"])
    
    return jwt.encode(payload, SECRET_KEY, ALGORITHM)

def create_access_token(data: dict):
    return _create_token(data, timedelta(minutes = ACCESS_TOKEN_EXPIRE_MINUTES))

def refresh_access_token(data: dict):
    return _create_token(data, timedelta(days = REFRESH_TOKEN_EXPIRE_DAYS))

def decode_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms = [ALGORITHM])
        print(f"Payload del token: {payload}")
        return payload
    except ExpiredSignatureError:
        print("El token ha expirado")
        return None
    except JWTError as e:
        print(f'Error JWT general: {e}')
        return None