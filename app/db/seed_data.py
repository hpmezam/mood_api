# app/db/seed_data.py
from sqlmodel import Session, select
from app.models.user import User
from app.utils.security import hash_password
import os


def create_superadmin(db: Session) -> None:
    """
    Crea el usuario superadministrador inicial si no existe.

    - Se ejecuta al arrancar la aplicación
    - Es idempotente (no crea duplicados)
    """

    existing_superadmin = db.exec(
        select(User).where(User.is_superadmin == True)
    ).first()

    if existing_superadmin:
        return

    superadmin = User(
        username="root",
        hashed_password=hash_password(
            os.getenv("SUPERADMIN_PASSWORD", "root123")
        ),
        is_superadmin=True,
        is_active=True
    )

    db.add(superadmin)
    db.commit()
    db.refresh(superadmin)
