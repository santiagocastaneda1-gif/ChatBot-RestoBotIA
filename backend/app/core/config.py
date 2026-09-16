"""
Configuración central de RestoBot IA.
Todas las variables sensibles (tokens, DB, etc.) se leen de un .env
(ver .env.example) para cumplir RNF02: no guardar credenciales en el código.
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # --- WhatsApp Business API (Meta / Cloud API) ---
    WHATSAPP_TOKEN: str = "CHANGE_ME"
    WHATSAPP_PHONE_NUMBER_ID: str = "CHANGE_ME"
    WHATSAPP_VERIFY_TOKEN: str = "restobot-verify-token"

    # --- Base de datos ---
    # TODO (Entregable 4, punto 6): definir si se usa PostgreSQL o MongoDB.
    # Por ahora usamos SQLite para poder correr el proyecto localmente sin
    # infraestructura extra. Cambiar DATABASE_URL cuando se decida.
    DATABASE_URL: str = "sqlite:///./restobot.db"

    # --- NLP / LLM ---
    # TODO (Entregable 4, punto 6): definir qué motor de NLP/LLM se usará
    # (Claude, OpenAI, un modelo local, etc.) y si la conversación será
    # texto libre o basada en menús de botones.
    LLM_PROVIDER: str = "stub"
    LLM_API_KEY: str = "CHANGE_ME"

    # --- Reglas de negocio ---
    RESTAURANT_NAME: str = "Mi Restaurante"

    class Config:
        env_file = ".env"


settings = Settings()
