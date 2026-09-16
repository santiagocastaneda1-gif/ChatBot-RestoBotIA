"""
Vercel espera un archivo dentro de /api que exponga la app ASGI.
Este archivo solo reexporta la app real definida en app/main.py, para no
duplicar lógica ni romper cómo corre el proyecto localmente.
"""
from app.main import app  # noqa: F401
