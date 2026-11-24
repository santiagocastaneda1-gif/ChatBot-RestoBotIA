"""
RestoBot IA - Backend
Punto de entrada de la API. Une el webhook de WhatsApp con el menú, los
pedidos, la autenticación y el panel de administración en React.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.models import db_models
from app.models.database import Base, engine
from app.routers import ai_chat, auth, conversations, menu, orders, public_api, whatsapp

Base.metadata.create_all(bind=engine)


def _ensure_restaurant_columns() -> None:
    """Add tenant columns when upgrading an existing database in place."""
    inspector = inspect(engine)
    with engine.begin() as connection:
        columns = {column["name"] for column in inspector.get_columns("users")}
        if "auth_user_id" not in columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN auth_user_id VARCHAR"))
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

        restaurant_columns = {column["name"] for column in inspector.get_columns("restaurants")}
        if "is_active" not in restaurant_columns:
            connection.execute(text("ALTER TABLE restaurants ADD COLUMN is_active BOOLEAN DEFAULT FALSE"))
        if "description" not in restaurant_columns:
            connection.execute(text("ALTER TABLE restaurants ADD COLUMN description VARCHAR"))
        if "logo_url" not in restaurant_columns:
            connection.execute(text("ALTER TABLE restaurants ADD COLUMN logo_url VARCHAR"))

        product_columns = {column["name"] for column in inspector.get_columns("products")}
        if "image_url" not in product_columns:
            connection.execute(text("ALTER TABLE products ADD COLUMN image_url VARCHAR"))
        if engine.dialect.name == "sqlite" and "category" not in product_columns:
            connection.execute(text("ALTER TABLE products ADD COLUMN category VARCHAR"))

        if engine.dialect.name == "sqlite":
            item_columns = {column["name"] for column in inspector.get_columns("order_items")}
            if "product_name" not in item_columns:
                connection.execute(text("ALTER TABLE order_items ADD COLUMN product_name VARCHAR"))
            if "unit_price" not in item_columns:
                connection.execute(text("ALTER TABLE order_items ADD COLUMN unit_price FLOAT"))

        order_columns = {column["name"] for column in inspector.get_columns("orders")}
        if "tracking_token" not in order_columns:
            connection.execute(text("ALTER TABLE orders ADD COLUMN tracking_token VARCHAR"))
        if "payment_status" not in order_columns:
            connection.execute(text("ALTER TABLE orders ADD COLUMN payment_status VARCHAR DEFAULT 'pending'"))
        if "payment_method" not in order_columns:
            connection.execute(text("ALTER TABLE orders ADD COLUMN payment_method VARCHAR"))
        if "customer_confirmed" not in order_columns:
            connection.execute(text("ALTER TABLE orders ADD COLUMN customer_confirmed BOOLEAN DEFAULT FALSE"))
        if "next_transition_at" not in order_columns:
            connection.execute(text("ALTER TABLE orders ADD COLUMN next_transition_at TIMESTAMP"))
        if "updated_at" not in order_columns:
            connection.execute(text("ALTER TABLE orders ADD COLUMN updated_at TIMESTAMP"))

        conversation_columns = {column["name"] for column in inspector.get_columns("conversation_states")}
        if "session_id" not in conversation_columns:
            connection.execute(text("ALTER TABLE conversation_states ADD COLUMN session_id VARCHAR"))
        if "messages_json" not in conversation_columns:
            connection.execute(text("ALTER TABLE conversation_states ADD COLUMN messages_json TEXT DEFAULT '[]'"))


_ensure_restaurant_columns()

app = FastAPI(
    title="RestoBot IA API",
    description="Chatbot de atención al cliente y gestión de pedidos por WhatsApp",
    version="1.0.0",
)

app.include_router(auth.router)
app.include_router(public_api.router)
app.include_router(ai_chat.router)
app.include_router(whatsapp.router)
app.include_router(menu.router)
app.include_router(orders.router)
app.include_router(conversations.router)


@app.get("/")
def health_check():
    return {
        "status": "ok",
        "service": "RestoBot IA",
        "chat_engine": "rules",
    }


# Wrap the entire application so even unhandled HTTP 500 responses carry CORS headers.
app = CORSMiddleware(
    app=app,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://chat-bot-resto-bot-f0o6o4o9e.vercel.app",
        "https://chat-bot-resto-bot-2p74m19g0.vercel.app",
        "https://chat-bot-resto-bot-ia.vercel.app",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)
