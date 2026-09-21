"""
Capa de acceso a datos.
NOTA: se deja SQLite + SQLAlchemy como placeholder funcional. En el
Entregable 4 quedó como pregunta abierta si se usará PostgreSQL o MongoDB
(modelo de datos aún no cerrado con el equipo). Cuando se decida, solo hay
que cambiar DATABASE_URL en core/config.py (y, si se opta por MongoDB,
reemplazar este archivo por un cliente motor/pymongo).
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings

connect_args = {"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
if "sqlite" not in settings.DATABASE_URL and "sslmode=" not in settings.DATABASE_URL:
    connect_args["sslmode"] = "require"

engine = create_engine(settings.DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
