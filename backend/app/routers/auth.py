"""Restaurant profile provisioning for Supabase Auth users."""
import requests
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_current_user, get_supabase_user
from app.models import db_models
from app.models.database import get_db
from app.models.schemas import RestaurantRegistration, RestaurantSettingsUpdate

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    payload: RestaurantRegistration,
    supabase_user: dict = Depends(get_supabase_user),
    db: Session = Depends(get_db),
):
    """Create the public restaurant profile for an existing Supabase user."""
    user_metadata = supabase_user.get("user_metadata") or {}
    if (
        payload.accepted_policy is not True
        or user_metadata.get("accepted_policy") is not True
        or user_metadata.get("policy_version") != payload.policy_version
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debes aceptar la política de tratamiento de datos personales para crear la cuenta.",
        )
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
        "is_active": user.restaurant.is_active,
        "description": user.restaurant.description,
        "logo_url": user.restaurant.logo_url,
    }


@router.patch("/restaurant")
def update_restaurant(
    payload: RestaurantSettingsUpdate,
    user: db_models.UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Solo un administrador puede configurar el restaurante")
    restaurant = db.query(db_models.RestaurantDB).filter_by(id=user.restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurante no encontrado")
    restaurant.is_active = payload.is_active
    restaurant.description = payload.description
    if payload.logo_url is not None:
        restaurant.logo_url = payload.logo_url
    db.commit()
    db.refresh(restaurant)
    return {
        "id": restaurant.id,
        "name": restaurant.name,
        "is_active": restaurant.is_active,
        "description": restaurant.description,
    }


@router.delete("/me")
def delete_current_account(
    user: db_models.UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete the authenticated account and all restaurant-owned data."""
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Solo un administrador puede eliminar la cuenta")
    if not settings.SUPABASE_SERVICE_ROLE_KEY:
        raise HTTPException(
            status_code=503,
            detail="La eliminación de cuentas requiere configurar SUPABASE_SERVICE_ROLE_KEY en el backend",
        )

    auth_user_id = user.auth_user_id
    restaurant_id = user.restaurant_id
    order_ids = [
        order_id
        for (order_id,) in db.query(db_models.OrderDB.id).filter_by(
            restaurant_id=restaurant_id
        ).all()
    ]
    auth_response = requests.delete(
        f"{settings.SUPABASE_URL}/auth/v1/admin/users/{auth_user_id}",
        headers={
            "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
            "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
        },
        timeout=10,
    )
    if auth_response.status_code not in (200, 204):
        raise HTTPException(
            status_code=502,
            detail=f"No se pudo eliminar la cuenta de autenticación ({auth_response.status_code})",
        )

    db.query(db_models.ConversationStateDB).filter_by(restaurant_id=restaurant_id).delete(
        synchronize_session=False
    )
    item_filter = [db_models.OrderItemDB.restaurant_id == restaurant_id]
    if order_ids:
        item_filter.append(db_models.OrderItemDB.order_id.in_(order_ids))
    db.query(db_models.OrderItemDB).filter(or_(*item_filter)).delete(synchronize_session=False)
    db.query(db_models.OrderDB).filter_by(restaurant_id=restaurant_id).delete(
        synchronize_session=False
    )
    db.query(db_models.ProductDB).filter_by(restaurant_id=restaurant_id).delete(
        synchronize_session=False
    )
    db.query(db_models.UserDB).filter_by(restaurant_id=restaurant_id).delete(
        synchronize_session=False
    )
    db.query(db_models.RestaurantDB).filter_by(id=restaurant_id).delete(
        synchronize_session=False
    )
    db.commit()
    return {"deleted": True}


@router.post("/login")
def legacy_login():
    raise HTTPException(
        status_code=410,
        detail="El login se gestiona con Supabase Auth desde el frontend",
    )
