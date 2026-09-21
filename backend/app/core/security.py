"""Supabase Auth token validation and restaurant role checks."""
import requests
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import db_models
from app.models.database import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def get_supabase_user(token: str = Depends(oauth2_scheme)) -> dict:
    response = requests.get(
        f"{settings.SUPABASE_URL}/auth/v1/user",
        headers={"apikey": settings.SUPABASE_PUBLISHABLE_KEY, "Authorization": f"Bearer {token}"},
        timeout=10,
    )
    if response.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Supabase rechazó la sesión ({response.status_code})",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return response.json()


def get_current_user(
    supabase_user: dict = Depends(get_supabase_user),
    db: Session = Depends(get_db),
) -> db_models.UserDB:
    user = db.query(db_models.UserDB).filter_by(auth_user_id=supabase_user["id"]).first()
    if user is None:
        raise HTTPException(status_code=403, detail="El usuario no tiene un restaurante configurado")
    return user


def require_role(*allowed_roles: str):
    def dependency(user: db_models.UserDB = Depends(get_current_user)) -> db_models.UserDB:
        if user.role not in allowed_roles:
            raise HTTPException(status_code=403, detail="No tienes permisos para esta acción")
        return user

    return dependency
