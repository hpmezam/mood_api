# Importaciones
from pathlib import Path
from functools import lru_cache
from typing import Literal, Annotated
from pydantic_core import MultiHostUrl
from app.core.validators import parse_cors
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import (
    AnyUrl,
    BeforeValidator,
    Field,
    computed_field,
    PostgresDsn
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# ----------------------------
# Configuración de Base de Datos
# ----------------------------
class Settings(BaseSettings):
    # Configuración del .env
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",            # Carga automáticamente .env
        env_file_encoding='utf-8',  # Evita errores con tildes / UTF-8
        extra='ignore',              # Ignora variables extra (no rompe la app)
        env_ignore_empty=True       # Si una variable está vacía → no la usa
    )
    
    # Atributos de configuración
    PROJECT_NAME: str = "Distributed Ledger API"
    DOMAIN: str = "localhost"
    ENVIRONMENT: Literal["local", "staging", "production"] = "local"
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int
    
    # Cors
    BACKEND_CORS_ORIGINS: Annotated[
        list[AnyUrl] | str,             # AnyURL - valida que sean URLs reales
        BeforeValidator(parse_cors)     # parse_cors - convierte string → lista
    ] = Field(default_factory=list)
    
    # Motor de Base de Datos
    DB_ENGINE: Literal["sqlite", "postgresql"] = "sqlite"
    
    # SQLite
    SQLITE_DB_FILE: str = "panaderia.db"

    # Configuración de PostgreSQL
    POSTGRESQL_USERNAME: str | None = None
    POSTGRESQL_PASSWORD: str | None = None
    POSTGRESQL_SERVER: str | None = None
    POSTGRESQL_PORT: int | None = None
    POSTGRESQL_DATABASE: str | None = None
   
    @computed_field
    @property
    def server_host(self) -> str:
        if self.ENVIRONMENT == "local":
            return f'http://{self.DOMAIN}'
        return f'https://{self.DOMAIN}'
    
    @computed_field
    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        if self.DB_ENGINE == "sqlite":
            return f"sqlite:///./{self.SQLITE_DB_FILE}"
    
        return (
            f"postgresql+psycopg2://{self.POSTGRESQL_USERNAME}:"
            f"{self.POSTGRESQL_PASSWORD}@"
            f"{self.POSTGRESQL_SERVER}:"
            f"{self.POSTGRESQL_PORT}/"
            f"{self.POSTGRESQL_DATABASE}"
            f"?sslmode=require"
        )

@lru_cache
def get_settings() -> Settings:
    return Settings()