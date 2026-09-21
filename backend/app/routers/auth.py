"""Restaurant profile provisioning for Supabase Auth users."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, get_supabase_user
from app.models import db_models
from app.models.database import get_db
from app.models.schemas import RestaurantRegistration

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    payload: RestaurantRegistration,
    supabase_user: dict = Depends(get_supabase_user),
    db: Session = Depends(get_db),
):
    """Create the public restaurant profile for an existing Supabase user."""
    auth_user_id = supabase_user["id"]
    existing = db.query(db_models.UserDB).filter_by(auth_user_id=auth_user_id).first()
    if existing:
        return {
            "username": existing.username,
            "restaurant": existing.restaurant.name if existing.restaurant else None,
            "restaurant_id": existing.restaurant_id,
        }

    restaurant = db_models.RestaurantDB(
        name=payload.restaurant.strip(),
        business_type=payload.business_type.strip(),
        plan=payload.plan.strip(),
    )
    db.add(restaurant)
    db.flush()
    db.add(
        db_models.UserDB(
            auth_user_id=auth_user_id,
            username=supabase_user.get("email", "").lower(),
            full_name=payload.owner.strip(),
            role="admin",
            restaurant_id=restaurant.id,
        )
    )
    db.commit()
    return {"username": supabase_user.get("email"), "restaurant": restaurant.name, "restaurant_id": restaurant.id}


@router.get("/me")
def current_profile(user: db_models.UserDB = Depends(get_current_user)):
    if not user.restaurant:
        raise HTTPException(status_code=404, detail="El usuario no tiene un restaurante asociado")
    return {
        "username": user.username,
        "role": user.role,
        "restaurant_id": user.restaurant_id,
        "restaurant": user.restaurant.name if user.restaurant else None,
    }


@router.post("/login")
def legacy_login():
    raise HTTPException(
        status_code=410,
        detail="El login se gestiona con Supabase Auth desde el frontend",
    )
