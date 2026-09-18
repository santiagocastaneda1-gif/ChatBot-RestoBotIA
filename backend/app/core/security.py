"""
Seguridad del panel admin: hashing de contraseñas y JWT.
No se guardan contraseñas en texto plano (RNF02).

Nota: se usa la librería `bcrypt` directamente en vez de `passlib`, porque
passlib (sin mantenimiento activo) no es compatible con las versiones
recientes de bcrypt (4.1+) y rompe con un AttributeError/ValueError al
arrancar.
"""
from datetime import datetime, timedelta

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import db_models
from app.models.database import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def hash_password(password: str) -> str:
    # bcrypt solo admite hasta 72 bytes; se recorta por seguridad ante
    # contraseñas inusualmente largas en vez de fallar.
    password_bytes = password.encode("utf-8")[:72]
    return bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    password_bytes = plain_password.encode("utf-8")[:72]
    return bcrypt.checkpw(password_bytes, hashed_password.encode("utf-8"))


def create_access_token(username: str, role: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    payload = {"sub": username, "role": role, "exp": expire}
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> db_models.UserDB:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudo validar la sesión",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise credentials_error
    except JWTError:
        raise credentials_error

    user = db.query(db_models.UserDB).filter_by(username=username).first()
    if user is None:
        raise credentials_error
    return user


def require_role(*allowed_roles: str):
    """Dependencia para restringir un endpoint a ciertos roles.
    Uso: Depends(require_role("admin"))"""

    def dependency(user: db_models.UserDB = Depends(get_current_user)) -> db_models.UserDB:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para esta acción",
            )
        return user

    return dependency
