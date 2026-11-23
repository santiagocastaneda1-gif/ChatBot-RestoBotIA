"""
Configuración central de RestoBot IA.
Todas las variables sensibles (tokens, DB, etc.) se leen de un .env
(ver .env.example) para cumplir RNF02: no guardar credenciales en el código.
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # --- Compatibilidad con variables heredadas del backend ---
    JWT_SECRET_KEY: str = ""
    DEFAULT_ADMIN_USERNAME: str = ""
    DEFAULT_ADMIN_PASSWORD: str = ""

    # --- WhatsApp Business API (Meta / Cloud API) ---
    WHATSAPP_TOKEN: str = "CHANGE_ME"
    WHATSAPP_PHONE_NUMBER_ID: str = "CHANGE_ME"
    WHATSAPP_VERIFY_TOKEN: str = "restobot-verify-token"

    # --- Base de datos ---
    # Localmente usamos SQLite para no depender de infraestructura extra.
    # IMPORTANTE: en Vercel el sistema de archivos es efímero (serverless),
    # así que SQLite NO sirve en producción. Para desplegar el backend ahí
    # hay que usar una base externa (ej. Postgres en Neon o Supabase, ambos
    # con capa gratuita) y poner esa URL como variable de entorno en Vercel.
    DATABASE_URL: str = "sqlite:///./restobot.db"
    SUPABASE_URL: str = "https://zoxadvvbqxjioybfkomr.supabase.co"
    SUPABASE_PUBLISHABLE_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""

    # --- NLP / LLM ---
    # TODO (Entregable 4, punto 6): definir qué motor de NLP/LLM se usará
    # (Claude, OpenAI, un modelo local, etc.) y si la conversación será
    # texto libre o basada en menús de botones.
    LLM_PROVIDER: str = "stub"
    LLM_API_KEY: str = "CHANGE_ME"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    ORDER_AUTOMATION_SECONDS: int = 30

    # --- Reglas de negocio ---
    RESTAURANT_NAME: str = "Mi Restaurante"

    class Config:
        env_file = ".env"


settings = Settings()
