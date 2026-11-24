"""
RestoBot IA - Backend
Punto de entrada de la API. Une el webhook de WhatsApp con el menú, los
pedidos, la autenticación y el panel de administración en React.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import ai_chat, auth, conversations, menu, orders, public_api, whatsapp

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
