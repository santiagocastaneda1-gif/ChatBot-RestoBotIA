"""Login del panel admin. Devuelve un JWT con el rol del usuario embebido."""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models import db_models
from app.models.database import get_db
from app.models.schemas import RestaurantRegistration

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RestaurantRegistration, db: Session = Depends(get_db)):
    """Create a restaurant tenant and its first administrator."""
    username = payload.email.strip().lower()
    if db.query(db_models.UserDB).filter_by(username=username).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una cuenta con ese correo",
        )

    restaurant = db_models.RestaurantDB(
        name=payload.restaurant.strip(),
        business_type=payload.business_type.strip(),
        plan=payload.plan.strip(),
    )
    db.add(restaurant)
    db.flush()
    db.add(
        db_models.UserDB(
            username=username,
            full_name=payload.owner.strip(),
            hashed_password=hash_password(payload.password),
            role="admin",
            restaurant_id=restaurant.id,
        )
    )
    db.commit()
    return {
        "username": username,
        "restaurant": restaurant.name,
        "restaurant_id": restaurant.id,
    }


@router.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    username = form.username.strip().lower()
    user = db.query(db_models.UserDB).filter_by(username=username).first()
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos",
        )
    token = create_access_token(user.username, user.role)
    return {
        "access_token": token,
        "token_type": "bearer",
        "username": user.username,
        "role": user.role,
        "restaurant_id": user.restaurant_id,
        "restaurant": user.restaurant.name if user.restaurant else None,
    }
