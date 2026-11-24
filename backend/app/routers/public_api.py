from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from fastapi import Depends

from app.models import db_models
from app.models.database import get_db
from app.services.order_service import advance_order, find_order

router = APIRouter(prefix="/public", tags=["public"])


class PublicRestaurant(BaseModel):
    id: int
    name: str
    business_type: str
    description: str | None = None
    logo_url: str | None = None


class PublicProduct(BaseModel):
    id: int
    name: str
    description: str
    price: float
    available: bool
    image_url: str | None = None
    category: str | None = None


@router.get("/restaurants", response_model=list[PublicRestaurant])
def list_active_restaurants(db: Session = Depends(get_db)):
    restaurants = db.query(db_models.RestaurantDB).filter_by(is_active=True).order_by(
        db_models.RestaurantDB.name.asc()
    ).all()
    return [
        PublicRestaurant(
            id=r.id,
            name=r.name,
            business_type=r.business_type,
            description=r.description,
            logo_url=r.logo_url,
        )
        for r in restaurants
    ]


@router.get("/restaurants/{restaurant_id}/menu", response_model=list[PublicProduct])
def list_restaurant_menu(restaurant_id: int, db: Session = Depends(get_db)):
    restaurant = db.query(db_models.RestaurantDB).filter_by(
        id=restaurant_id, is_active=True
    ).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurante no disponible")

    products = db.query(db_models.ProductDB).filter_by(
        restaurant_id=restaurant_id, available=True, deleted_at=None
    ).order_by(db_models.ProductDB.name.asc()).all()
    return [
        PublicProduct(
            id=p.id,
            name=p.name,
            description=p.description or "",
            price=p.price,
            available=p.available,
            image_url=p.image_url,
            category=p.category,
        )
        for p in products
    ]


class PublicOrderLookup(BaseModel):
    tracking_token: str = Field(min_length=32, max_length=128)


class PublicOrderItem(BaseModel):
    product_name: str
    quantity: int
    unit_price: float | None


class PublicOrder(BaseModel):
    id: int
    restaurant_id: int
    status: str
    total: float
    created_at: str
    items: list[PublicOrderItem]
    restaurant_name: str
    payment_status: str
    customer_confirmed: bool


@router.post("/orders/{tracking_token}/lookup", response_model=PublicOrder)
def lookup_public_order(
    tracking_token: str,
    db: Session = Depends(get_db),
):
    order = find_order(db, tracking_token)
    if not order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    advance_order(db, order)

    items = db.query(db_models.OrderItemDB).filter_by(order_id=order.id).all()
    result_items: list[PublicOrderItem] = []
    for item in items:
        product = db.query(db_models.ProductDB).filter_by(id=item.product_id).first()
        result_items.append(PublicOrderItem(
            product_name=item.product_name or (product.name if product else "Producto"),
            quantity=item.quantity,
            unit_price=item.unit_price,
        ))

    restaurant = db.query(db_models.RestaurantDB).filter_by(id=order.restaurant_id).first()
    return PublicOrder(
        id=order.id,
        restaurant_id=order.restaurant_id,
        status=order.status,
        total=order.total,
        created_at=order.created_at.isoformat(),
        items=result_items,
        restaurant_name=restaurant.name if restaurant else "Restaurante",
        payment_status=order.payment_status,
        customer_confirmed=order.customer_confirmed,
    )


@router.post("/orders/lookup", response_model=PublicOrder)
def lookup_public_order_secure(
    x_order_token: str = Header(min_length=32, max_length=128),
    db: Session = Depends(get_db),
):
    return lookup_public_order(x_order_token, db)


class PublicNotification(BaseModel):
    id: int
    event_type: str
    title: str
    message: str
    is_read: bool
    created_at: str


@router.get("/orders/{tracking_token}/notifications", response_model=list[PublicNotification])
def list_order_notifications(tracking_token: str, db: Session = Depends(get_db)):
    order = find_order(db, tracking_token)
    if not order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    advance_order(db, order)
    notifications = db.query(db_models.OrderNotificationDB).filter_by(
        order_id=order.id
    ).order_by(db_models.OrderNotificationDB.created_at.desc()).all()
    return [
        PublicNotification(
            id=n.id,
            event_type=n.event_type,
            title=n.title,
            message=n.message,
            is_read=n.is_read,
            created_at=n.created_at.isoformat(),
        )
        for n in notifications
    ]


@router.post("/orders/notifications", response_model=list[PublicNotification])
def list_order_notifications_secure(
    x_order_token: str = Header(min_length=32, max_length=128),
    db: Session = Depends(get_db),
):
    return list_order_notifications(x_order_token, db)
