"""RF02 (crear pedido), RF03 (estado del pedido), RF04 (panel admin)."""
from datetime import datetime
from secrets import token_urlsafe

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.models import db_models
from app.models.database import get_db
from app.models.schemas import Order, OrderCreate, OrderStatusUpdate

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("/stats/summary", dependencies=[Depends(get_current_user)])
def get_stats(user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Métricas rápidas para el dashboard del panel admin (RF04)."""
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    all_orders = db.query(db_models.OrderDB).filter_by(restaurant_id=user.restaurant_id).all()
    today_orders = [o for o in all_orders if o.created_at >= today_start]

    by_status = {}
    for o in all_orders:
        by_status[o.status] = by_status.get(o.status, 0) + 1

    return {
        "orders_today": len(today_orders),
        "revenue_today": sum(o.total for o in today_orders),
        "orders_total": len(all_orders),
        "revenue_total": sum(o.total for o in all_orders),
        "by_status": by_status,
    }


@router.post("", response_model=Order)
def create_order(order: OrderCreate, db: Session = Depends(get_db)):
    restaurant = db.query(db_models.RestaurantDB).filter_by(
        id=order.restaurant_id, is_active=True
    ).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurante no disponible")
    if not order.items:
        raise HTTPException(status_code=400, detail="El pedido debe incluir productos")

    total = 0.0
    for item in order.items:
        product = db.query(db_models.ProductDB).filter_by(
            id=item.product_id, restaurant_id=order.restaurant_id, available=True
        ).first()
        if not product:
            raise HTTPException(
                status_code=400,
                detail=f"El producto {item.product_id} no existe o no está disponible",
            )
        total += product.price * item.quantity

    db_order = db_models.OrderDB(
        customer_phone=order.customer_phone,
        delivery_address=order.delivery_address,
        notes=order.notes,
        restaurant_id=order.restaurant_id,
        status="pendiente",
        total=round(total, 2),
        tracking_token=token_urlsafe(32),
    )
    db.add(db_order)
    db.commit()
    db.refresh(db_order)

    for item in order.items:
        db.add(
            db_models.OrderItemDB(
                    order_id=db_order.id,
                    product_id=item.product_id,
                    quantity=item.quantity,
                    restaurant_id=order.restaurant_id,
            )
        )
    db.commit()
    db.refresh(db_order)
    return db_order


@router.get("", response_model=list[Order], dependencies=[Depends(get_current_user)])
def list_orders(user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Usado por el panel admin (RF04) para ver los pedidos entrantes."""
    return db.query(db_models.OrderDB).filter_by(
        restaurant_id=user.restaurant_id
    ).order_by(db_models.OrderDB.created_at.desc()).all()


@router.get("/{order_id}", response_model=Order, dependencies=[Depends(get_current_user)])
def get_order(order_id: int, user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Usado por HU-01 / RF03: el cliente consulta el estado de su pedido."""
    db_db_order = db.query(db_models.OrderDB).filter_by(
        id=order_id, restaurant_id=user.restaurant_id
    ).first()
    db_order = db_db_order
    if not db_order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return db_order


@router.patch("/{order_id}/status", response_model=Order, dependencies=[Depends(get_current_user)])
def update_order_status(order_id: int, update: OrderStatusUpdate, user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """RF04: el administrador cambia el estado desde el panel."""
    db_order = db.query(db_models.OrderDB).filter_by(
        id=order_id, restaurant_id=user.restaurant_id
    ).first()
    if not db_order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    db_order.status = update.status.value
    db.commit()
    db.refresh(db_order)
    # TODO: notificar al cliente por WhatsApp el nuevo estado (HU-03, criterio 2)
    return db_order
