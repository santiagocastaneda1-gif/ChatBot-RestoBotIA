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
    # Localmente usamos SQLite para no depender de infraestructura extra.
    # IMPORTANTE: en Vercel el sistema de archivos es efímero (serverless),
    # así que SQLite NO sirve en producción. Para desplegar el backend ahí
    # hay que usar una base externa (ej. Postgres en Neon o Supabase, ambos
    # con capa gratuita) y poner esa URL como variable de entorno en Vercel.
    DATABASE_URL: str = "sqlite:///./restobot.db"

    # --- NLP / LLM ---
    # TODO (Entregable 4, punto 6): definir qué motor de NLP/LLM se usará
    # (Claude, OpenAI, un modelo local, etc.) y si la conversación será
    # texto libre o basada en menús de botones.
    LLM_PROVIDER: str = "stub"
    LLM_API_KEY: str = "CHANGE_ME"

    # --- Reglas de negocio ---
    RESTAURANT_NAME: str = "Mi Restaurante"

    # --- Autenticación del panel admin ---
    JWT_SECRET_KEY: str = "CHANGE_ME_dev_only_secret"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 12  # 12 horas

    # Al arrancar por primera vez (base de datos sin usuarios), se crea
    # automáticamente un usuario admin con estas credenciales, para no
    # tener que insertarlo a mano en Supabase. Cámbialas en producción.
    DEFAULT_ADMIN_USERNAME: str = "admin"
    DEFAULT_ADMIN_PASSWORD: str = "CHANGE_ME_before_deploy"

    class Config:
        env_file = ".env"


settings = Settings()
