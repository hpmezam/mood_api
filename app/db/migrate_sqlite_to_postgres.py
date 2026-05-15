from sqlmodel import Session, SQLModel, create_engine, select
from sqlalchemy import text, inspect

# Carga TODOS los modelos
from app.db import base

# ----------------------------
# Engines
# ----------------------------

sqlite_engine = create_engine(
    "sqlite:///./panaderia.db",
    connect_args={"check_same_thread": False}
)

postgres_engine = create_engine(
    "postgresql+psycopg2://henry:8N6hxnfbDCHUMrm56jh7SBriSzHuRlKY@dpg-d7jb3jegvqtc73e0f9ig-a.ohio-postgres.render.com:5432/panaderia_6j9u?sslmode=require",
    pool_pre_ping=True,
    pool_recycle=300
)

# ----------------------------
# Crear tablas
# ----------------------------
SQLModel.metadata.create_all(postgres_engine)



# ----------------------------
# Migración total
# ----------------------------
def migrate_all():
    inspector = inspect(sqlite_engine)

    with Session(sqlite_engine) as sqlite_session, Session(postgres_engine) as pg_session:

        for table in SQLModel.metadata.sorted_tables:
            table_name = table.name
            print(f"Migrando: {table_name}")

            # Obtener columnas reales desde SQLite
            columns = [col["name"] for col in inspector.get_columns(table_name)]

            if not columns:
                print(f"Tabla vacía o inexistente: {table_name}")
                continue

            query = f"SELECT {', '.join(columns)} FROM {table_name}"
            rows = sqlite_session.execute(text(query)).fetchall()

            if not rows:
                continue

            batch = []
            BATCH_SIZE = 50  # más seguro para Render

            for row in rows:
                batch.append(dict(row._mapping))

                if len(batch) >= BATCH_SIZE:
                    try:
                        pg_session.execute(table.insert(), batch)
                        pg_session.commit()
                    except Exception as e:
                        print(f"Error en lote de {table_name}: {e}")
                        pg_session.rollback()
                    batch = []

            # último batch
            if batch:
                try:
                    pg_session.execute(table.insert(), batch)
                    pg_session.commit()
                except Exception as e:
                    print(f"Error final en {table_name}: {e}")
                    pg_session.rollback()

        print("Migración completa")


if __name__ == "__main__":
    migrate_all()