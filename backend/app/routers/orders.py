"""RF02 (crear pedido), RF03 (estado del pedido), RF04 (panel admin)."""
from datetime import datetime, timedelta
import json
import logging
from secrets import token_urlsafe

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_role
from app.core.config import settings
from app.models import db_models
from app.models.database import get_db
from app.models.schemas import (
    DeliveryConfirmation,
    Order,
    OrderCreate,
    PaymentSimulation,
)
from app.services.order_service import add_notification, advance_order, find_order, token_hash

router = APIRouter(prefix="/orders", tags=["orders"])
logger = logging.getLogger(__name__)


class ArchiveOrdersRequest(BaseModel):
    order_ids: list[int] = Field(min_length=1)


def assume_authenticated_user(db: Session, user: db_models.UserDB):
    if not user.auth_user_id:
        raise HTTPException(status_code=403, detail="No se pudo verificar la identidad del usuario")
    db.execute(text("SET LOCAL ROLE authenticated"))
    rls_safe = db.execute(text("""
        select current_user = 'authenticated'
          and not r.rolsuper and not r.rolbypassrls and c.relrowsecurity
          and not pg_has_role(r.oid, c.relowner, 'USAGE')
        from pg_catalog.pg_roles r
        join pg_catalog.pg_class c on c.oid = 'public.order_history_archives'::regclass
        where r.rolname = current_user
    """)).scalar_one()
    if not rls_safe:
        raise HTTPException(status_code=503, detail="No está disponible la protección RLS del archivado")
    db.execute(text("select set_config('request.jwt.claim.sub', :subject, true)"),
               {"subject": user.auth_user_id})
    db.execute(text("select set_config('request.jwt.claims', :claims, true)"),
               {"claims": json.dumps({"sub": user.auth_user_id, "role": "authenticated"})})


def archive_as_authenticated_user(db: Session, user: db_models.UserDB, ids: set[int]):
    try:
        assume_authenticated_user(db, user)
        db.execute(text("""
            insert into public.order_history_archives (order_id, restaurant_id)
            values (:order_id, :restaurant_id)
        """), [{"order_id": order_id, "restaurant_id": user.restaurant_id} for order_id in sorted(ids)])
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError as exc:
        db.rollback()
        logger.warning("No se pudo archivar el historial con RLS: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail="No se pudo archivar de forma segura; actualiza el historial") from exc


@router.get("/stats/summary", dependencies=[Depends(get_current_user)])
def get_stats(user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Métricas rápidas para el dashboard del panel admin (RF04)."""
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    all_orders = db.query(db_models.OrderDB).filter_by(restaurant_id=user.restaurant_id).all()
    for order in all_orders:
        advance_order(db, order)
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

    token = order.tracking_token or token_urlsafe(32)
    if order.tracking_token:
        existing = find_order(db, token)
        if existing:
            if existing.restaurant_id != order.restaurant_id:
                raise HTTPException(status_code=409, detail="Identificador de pedido ya utilizado")
            return order_response(existing, token)

    total = 0.0
    products = {}
    for item in order.items:
        product = db.query(db_models.ProductDB).filter_by(
            id=item.product_id, restaurant_id=order.restaurant_id, available=True, deleted_at=None
        ).first()
        if not product:
            raise HTTPException(
                status_code=400,
                detail=f"El producto {item.product_id} no existe o no está disponible",
            )
        total += product.price * item.quantity
        products[item.product_id] = product

    db_order = db_models.OrderDB(
        customer_phone=order.customer_phone,
        delivery_address=order.delivery_address,
        notes=order.notes,
        restaurant_id=order.restaurant_id,
        status="pendiente",
        total=round(total, 2),
        tracking_token=token_hash(token),
        payment_status="pending",
        customer_confirmed=False,
        next_transition_at=None,
    )
    db.add(db_order)
    try:
        db.flush()
        add_notification(db, db_order, "pendiente")
        for item in order.items:
            db.add(db_models.OrderItemDB(
                    order_id=db_order.id,
                    product_id=item.product_id,
                    quantity=item.quantity,
                    restaurant_id=order.restaurant_id,
                    product_name=products[item.product_id].name,
                    unit_price=products[item.product_id].price,
            ))
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = find_order(db, token)
        if existing and existing.restaurant_id == order.restaurant_id:
            return order_response(existing, token)
        raise
    db.refresh(db_order)
    return order_response(db_order, token)


def order_response(order, token=None):
    return {
        "id": order.id, "restaurant_id": order.restaurant_id,
        "customer_phone": order.customer_phone, "delivery_address": order.delivery_address,
        "notes": order.notes, "items": order.items, "status": order.status,
        "created_at": order.created_at, "total": order.total, "tracking_token": token,
    }


def admin_order(db, order):
    product_ids = [item.product_id for item in order.items]
    products = {p.id: p for p in db.query(db_models.ProductDB).filter(
        db_models.ProductDB.id.in_(product_ids)
    ).all()} if product_ids else {}
    data = order_response(order)
    data["payment_status"] = order.payment_status
    data["items"] = [{
        "product_id": item.product_id, "quantity": item.quantity,
        "product_name": item.product_name or (products[item.product_id].name if item.product_id in products else "Producto"),
        "unit_price": item.unit_price,
    } for item in order.items]
    data["history"] = [{
        "event_type": n.event_type, "title": n.title, "created_at": n.created_at.isoformat(),
    } for n in db.query(db_models.OrderNotificationDB).filter_by(order_id=order.id).order_by(
        db_models.OrderNotificationDB.created_at.asc(), db_models.OrderNotificationDB.id.asc()
    ).all()]
    return data


def archived_order_ids(db: Session, user: db_models.UserDB):
    if db.get_bind().dialect.name == "sqlite":
        archived = db.query(db_models.OrderHistoryArchiveDB.order_id).filter_by(
            restaurant_id=user.restaurant_id
        ).all()
    else:
        try:
            with Session(bind=db.get_bind()) as archive_db:
                assume_authenticated_user(archive_db, user)
                archived = archive_db.query(db_models.OrderHistoryArchiveDB.order_id).filter_by(
                    restaurant_id=user.restaurant_id
                ).all()
        except SQLAlchemyError as exc:
            logger.warning("No se pudo consultar el historial con RLS: %s", type(exc).__name__)
            raise HTTPException(status_code=503, detail="No se pudo consultar el historial de forma segura") from exc
    return {row[0] for row in archived}


@router.get("", dependencies=[Depends(get_current_user)])
def list_orders(user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Usado por el panel admin (RF04) para ver los pedidos entrantes."""
    if user.restaurant_id is None:
        raise HTTPException(status_code=403, detail="La cuenta no está asociada a un restaurante")
    archived_ids = archived_order_ids(db, user)
    result = db.query(db_models.OrderDB).filter(
        db_models.OrderDB.restaurant_id == user.restaurant_id,
        db_models.OrderDB.id.notin_(archived_ids),
    ).order_by(db_models.OrderDB.created_at.desc()).all()
    for order in result:
        advance_order(db, order)
    return [admin_order(db, order) for order in result]


@router.post("/history/archive")
def archive_order_history(
    payload: ArchiveOrdersRequest,
    user: db_models.UserDB = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    ids = set(payload.order_ids)
    if len(ids) != len(payload.order_ids) or not user.restaurant_id:
        raise HTTPException(status_code=400, detail="Selección de pedidos no válida")

    eligible = db.query(db_models.OrderDB.id).filter(
        db_models.OrderDB.id.in_(ids),
        db_models.OrderDB.restaurant_id == user.restaurant_id,
        db_models.OrderDB.status.in_(("entregado", "cancelado")),
    ).all()
    if len(eligible) != len(ids) or ids.intersection(archived_order_ids(db, user)):
        raise HTTPException(status_code=409, detail="La selección contiene pedidos no disponibles o no finalizados")

    archive_as_authenticated_user(db, user, ids)
    return {"archived": len(ids)}


@router.get("/{order_id}", dependencies=[Depends(get_current_user)])
def get_order(order_id: int, user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Usado por HU-01 / RF03: el cliente consulta el estado de su pedido."""
    db_db_order = db.query(db_models.OrderDB).filter_by(
        id=order_id, restaurant_id=user.restaurant_id
    ).first()
    db_order = db_db_order
    if not db_order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    advance_order(db, db_order)
    return admin_order(db, db_order)


@router.patch("/{order_id}/status", dependencies=[Depends(get_current_user)])
def update_order_status(order_id: int, user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    order = db.query(db_models.OrderDB).filter_by(id=order_id, restaurant_id=user.restaurant_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    raise HTTPException(status_code=409, detail="El estado avanza automáticamente.")


@router.post("/{tracking_token}/payment")
def simulate_payment(
    tracking_token: str,
    payment: PaymentSimulation,
    db: Session = Depends(get_db),
):
    order = find_order(db, tracking_token)
    if not order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    if order.payment_status == "approved":
        advance_order(db, order)
        return {
            "approved": True,
            "payment_status": "approved",
            "status": order.status,
        }
    if payment.approve:
        changed = db.query(db_models.OrderDB).filter(
            db_models.OrderDB.id == order.id,
            db_models.OrderDB.payment_status != "approved",
            db_models.OrderDB.status == "pendiente",
        ).update({
            db_models.OrderDB.payment_status: "approved",
            db_models.OrderDB.payment_method: payment.method,
            db_models.OrderDB.status: "aceptado",
            db_models.OrderDB.next_transition_at: datetime.utcnow() + timedelta(
                seconds=max(1, settings.ORDER_AUTOMATION_SECONDS)
            ),
        }, synchronize_session=False)
        db.expire(order)
        if not changed:
            if order.payment_status == "approved":
                advance_order(db, order)
                return {"approved": True, "payment_status": "approved", "status": order.status}
            raise HTTPException(status_code=409, detail="No se puede confirmar este pedido")
        add_notification(db, order, "payment_approved")
        add_notification(db, order, "aceptado")
    else:
        changed = db.query(db_models.OrderDB).filter(
            db_models.OrderDB.id == order.id,
            db_models.OrderDB.payment_status != "approved",
            db_models.OrderDB.status == "pendiente",
        ).update({
            db_models.OrderDB.payment_status: "rejected",
            db_models.OrderDB.payment_method: payment.method,
        }, synchronize_session=False)
        db.expire(order)
        if not changed:
            raise HTTPException(status_code=409, detail="El pedido ya fue confirmado")
        add_notification(db, order, "payment_rejected")

    db.commit()
    db.refresh(order)
    return {
        "approved": payment.approve,
        "payment_status": order.payment_status,
        "status": order.status,
        "tracking_token": tracking_token,
    }


@router.post("/payment")
def simulate_payment_secure(
    payment: PaymentSimulation,
    x_order_token: str = Header(min_length=32, max_length=128),
    db: Session = Depends(get_db),
):
    return simulate_payment(x_order_token, payment, db)


@router.post("/{tracking_token}/confirm-delivery")
def confirm_delivery(
    tracking_token: str,
    confirmation: DeliveryConfirmation,
    db: Session = Depends(get_db),
):
    if confirmation.tracking_token != tracking_token:
        raise HTTPException(status_code=400, detail="Identificador de pedido no válido")
    order = find_order(db, tracking_token)
    if not order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    advance_order(db, order)
    if order.customer_confirmed:
        return {"confirmed": True, "status": order.status, "already_confirmed": True}
    if order.status != "entregado":
        raise HTTPException(
            status_code=409,
            detail="Solo puedes confirmar un pedido que ya fue entregado",
        )
    changed = db.query(db_models.OrderDB).filter(
        db_models.OrderDB.id == order.id,
        db_models.OrderDB.customer_confirmed.is_(False),
        db_models.OrderDB.status == "entregado",
    ).update({db_models.OrderDB.customer_confirmed: True}, synchronize_session=False)
    if not changed:
        db.expire(order)
        if order.customer_confirmed:
            return {"confirmed": True, "status": order.status, "already_confirmed": True}
        raise HTTPException(status_code=409, detail="No se puede confirmar este pedido")
    add_notification(db, order, "customer_confirmed")
    db.commit()
    return {"confirmed": True, "status": order.status, "already_confirmed": False}


@router.post("/confirm-delivery")
def confirm_delivery_secure(
    confirmation: DeliveryConfirmation,
    x_order_token: str = Header(min_length=32, max_length=128),
    db: Session = Depends(get_db),
):
    return confirm_delivery(x_order_token, confirmation, db)
