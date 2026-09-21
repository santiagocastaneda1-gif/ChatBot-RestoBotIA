"""
RestoBot IA - Backend
Punto de entrada de la API. Une el webhook de WhatsApp con el menú, los
pedidos, la autenticación y el panel de administración en React.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.core.config import settings
from app.core.security import hash_password
from app.models import db_models
from app.models.database import Base, SessionLocal, engine
from app.routers import auth, conversations, menu, orders, whatsapp

Base.metadata.create_all(bind=engine)


def _ensure_restaurant_columns() -> None:
    """Add tenant columns when upgrading an existing database in place."""
    inspector = inspect(engine)
    with engine.begin() as connection:
        columns = {column["name"] for column in inspector.get_columns("users")}
        if "full_name" not in columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN full_name VARCHAR"))
        if "restaurant_id" not in columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN restaurant_id INTEGER"))

        for table in ("products", "orders", "order_items", "conversation_states"):
            columns = {column["name"] for column in inspector.get_columns(table)}
            if "restaurant_id" not in columns:
                connection.execute(
                    text(f"ALTER TABLE {table} ADD COLUMN restaurant_id INTEGER")
                )


_ensure_restaurant_columns()


def _bootstrap_admin_user() -> None:
    """Crea el primer usuario admin si la tabla de usuarios está vacía,
    para no tener que insertarlo a mano en Supabase."""
    db = SessionLocal()
    try:
        if db.query(db_models.UserDB).count() == 0:
            db.add(
                db_models.UserDB(
                    username=settings.DEFAULT_ADMIN_USERNAME,
                    hashed_password=hash_password(settings.DEFAULT_ADMIN_PASSWORD),
                    role="admin",
                )
            )
            db.commit()
    finally:
        db.close()


_bootstrap_admin_user()

app = FastAPI(
    title="RestoBot IA API",
    description="Chatbot de atención al cliente y gestión de pedidos por WhatsApp",
    version="1.0.0",
)

# Permite que el panel admin en React (localhost:5173 por defecto con Vite)
# consuma la API en desarrollo.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(whatsapp.router)
app.include_router(menu.router)
app.include_router(orders.router)
app.include_router(conversations.router)


@app.get("/")
def health_check():
    return {"status": "ok", "service": "RestoBot IA"}
