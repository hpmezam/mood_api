from pydantic import BaseModel
from typing import Optional, List


# ----------------------------
# Base
# ----------------------------
class RoleBase(BaseModel):
    name: str
    description: Optional[str] = None


# ----------------------------
# Crear rol
# ----------------------------
class RoleCreate(RoleBase):
    pass


# ----------------------------
# Actualizar rol
# ----------------------------
class RoleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


# ----------------------------
# Leer rol (simple)
# ----------------------------
class RoleRead(RoleBase):
    id: int
    is_active: bool
    class Config:
        from_attributes = True

class RoleSummary(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    class Config:
        from_attributes = True
# ----------------------------
# Rol con relaciones
# (útil para panel admin)
# ----------------------------
class RoleReadWithRelations(RoleRead):
    users: List[int] = []
    permissions: List[int] = []
    is_active: bool

