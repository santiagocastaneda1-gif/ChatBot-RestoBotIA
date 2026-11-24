"""Persist simulated transitions on demand, using atomic compare-and-swap."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import db_models

MESSAGES = {
    "pendiente": ("Pedido recibido", "Tu pedido fue recibido y está pendiente de confirmación."),
    "aceptado": ("Pedido confirmado", "Tu pedido fue confirmado en la simulación."),
    "en_preparacion": ("En preparación", "Tu pedido está en preparación."),
    "listo_despacho": ("Listo para despacho", "Tu pedido está listo para despacho."),
    "en_camino": ("En camino", "Tu pedido está en camino."),
    "entregado": ("Pedido entregado", "Tu pedido fue marcado como entregado."),
    "payment_approved": ("Pago aprobado", "El pago simulado fue aprobado."),
    "payment_rejected": ("Pago rechazado", "El pago simulado fue rechazado."),
    "customer_confirmed": ("Recepción confirmada", "El cliente confirmó la recepción."),
}
TRANSITIONS = {
    "pendiente": "aceptado",
    "recibido": "aceptado",
    "aceptado": "en_preparacion",
    "en_preparacion": "listo_despacho",
    "listo_despacho": "en_camino",
    "en_camino": "entregado",
}


def token_hash(token: str) -> str:
    return "sha256:" + sha256(token.encode("utf-8")).hexdigest()


def find_order(db: Session, token: str, restaurant_id: int | None = None):
    query = db.query(db_models.OrderDB).filter(or_(
        db_models.OrderDB.tracking_token == token_hash(token),
        and_(
            db_models.OrderDB.tracking_token == token,
            ~db_models.OrderDB.tracking_token.like("sha256:%"),
        ),
    ))
    if restaurant_id is not None:
        query = query.filter(db_models.OrderDB.restaurant_id == restaurant_id)
    return query.first()


def add_notification(db: Session, order: db_models.OrderDB, event: str, at=None) -> None:
    title, message = MESSAGES.get(event, (event, "El estado de tu pedido cambió."))
    if db.query(db_models.OrderNotificationDB.id).filter_by(order_id=order.id, event_type=event).first():
        return
    db.add(db_models.OrderNotificationDB(
        order_id=order.id, restaurant_id=order.restaurant_id,
        tracking_token=order.tracking_token, event_type=event, title=title,
        message=message, created_at=at or datetime.utcnow(),
    ))


def advance_order(db: Session, order: db_models.OrderDB, now=None) -> None:
    now = now or datetime.utcnow()
    while order.payment_status == "approved" and order.next_transition_at and order.status in TRANSITIONS:
        due = order.next_transition_at
        if due.tzinfo:
            due = due.astimezone(timezone.utc).replace(tzinfo=None)
        if due > now:
            break
        previous = order.status
        next_status = TRANSITIONS[previous]
        next_due = None if next_status == "entregado" else due + timedelta(
            seconds=max(1, settings.ORDER_AUTOMATION_SECONDS)
        )
        changed = db.query(db_models.OrderDB).filter(
            db_models.OrderDB.id == order.id,
            db_models.OrderDB.status == previous,
            db_models.OrderDB.payment_status == "approved",
            db_models.OrderDB.next_transition_at == order.next_transition_at,
        ).update({
            db_models.OrderDB.status: next_status,
            db_models.OrderDB.next_transition_at: next_due,
            db_models.OrderDB.updated_at: due,
        }, synchronize_session=False)
        if not changed:
            db.expire(order)
            continue
        db.expire(order)
        add_notification(db, order, next_status, due)
        db.flush()
    db.commit()
