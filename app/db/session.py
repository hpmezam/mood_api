# app/db/session.py
from sqlmodel import SQLModel, create_engine, Session
from app.core.config import get_settings
# from app.db.seed_data import seed_data
settings = get_settings()

# Crear engine según motor
if settings.DB_ENGINE == 'sqlite':
    engine = create_engine(
        settings.SQLALCHEMY_DATABASE_URI,
        connect_args={"check_same_thread": False},
        echo=settings.ENVIRONMENT == 'local'
    )
else:
    engine = create_engine(
        settings.SQLALCHEMY_DATABASE_URI,
        echo=settings.ENVIRONMENT == 'local'
    )


# Crear todas las tablas
def init_db() -> None:
    SQLModel.metadata.create_all(engine)

# with Session(engine) as session:
#     seed_data(session)

# Dependency para FastAPI
def get_db():
    with Session(engine) as session:
        yield session
