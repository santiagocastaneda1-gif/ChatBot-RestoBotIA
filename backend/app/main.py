"""
RestoBot IA - Backend
Punto de entrada de la API. Une el webhook de WhatsApp con el menú, los
pedidos y (a futuro) el panel de administración en React.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.models.database import Base, engine
from app.routers import conversations, menu, orders, whatsapp

Base.metadata.create_all(bind=engine)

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

app.include_router(whatsapp.router)
app.include_router(menu.router)
app.include_router(orders.router)
app.include_router(conversations.router)


@app.get("/")
def health_check():
    return {"status": "ok", "service": "RestoBot IA"}
