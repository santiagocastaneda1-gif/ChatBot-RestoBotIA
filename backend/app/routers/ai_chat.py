import json
import re
from datetime import datetime, timezone
from secrets import token_urlsafe
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session, load_only

from app.models import db_models
from app.models.database import get_db
from app.services.public_chat_service import detect_intent, normalize, respond
from app.services.order_service import advance_order, find_order

router = APIRouter(prefix="/public/chat", tags=["public-chat"])


class ChatCartItem(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class ChatRequest(BaseModel):
    restaurant_id: int
    message: str = Field(min_length=1, max_length=2000)
    session_id: str | None = Field(default=None, max_length=128)
    tracking_token: str | None = Field(default=None, max_length=128)
    cart: list[ChatCartItem] | None = None
    product_id: int | None = Field(default=None, gt=0)


class ChatProduct(BaseModel):
    id: int
    name: str
    description: str
    price: float
    available: bool
    image_url: str | None = None


class CartAction(BaseModel):
    type: Literal["add", "set", "remove"]
    product: ChatProduct
    quantity: int = Field(ge=0)


class ChatResponse(BaseModel):
    reply: str
    session_id: str
    needs_human: bool = False
    response_type: str
    products: list[ChatProduct] = Field(default_factory=list)
    actions: list[str] = Field(default_factory=list)
    cart_action: CartAction | None = None


def process_chat(payload: ChatRequest, db: Session) -> ChatResponse:
    restaurant = db.query(db_models.RestaurantDB).options(load_only(
        db_models.RestaurantDB.id, db_models.RestaurantDB.name,
        db_models.RestaurantDB.business_type, db_models.RestaurantDB.description,
    )).filter_by(id=payload.restaurant_id, is_active=True).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurante no disponible")

    if payload.session_id:
        if not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", payload.session_id):
            raise HTTPException(status_code=404, detail="Sesión de conversación no disponible")
        conversation = db.query(db_models.ConversationStateDB).filter_by(
            session_id=payload.session_id, restaurant_id=restaurant.id
        ).first()
        if not conversation:
            raise HTTPException(status_code=404, detail="Sesión de conversación no disponible")
        session_id = payload.session_id
    else:
        session_id = token_urlsafe(24)
        conversation = db_models.ConversationStateDB(
            phone=f"web:{session_id}", restaurant_id=restaurant.id,
            session_id=session_id, state="idle", cart_json="[]",
            messages_json="[]", needs_human=False,
        )
        db.add(conversation)

    full_history = json.loads(conversation.messages_json or "[]")[-200:]
    if conversation.needs_human:
        db.add(db_models.ConversationMessageDB(
            conversation_phone=conversation.phone,
            sender_type="customer",
            content=payload.message,
        ))
        conversation.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()
        return ChatResponse(
            reply="Tu conversación está en manos del equipo del restaurante. Puedes escribir aquí y una persona te responderá en este mismo chat.",
            session_id=session_id,
            needs_human=True,
            response_type="human_wait",
        )

    # Integra los mensajes de la atención humana al contexto del bot una sola vez.
    human_messages = db.query(db_models.ConversationMessageDB).filter_by(
        conversation_phone=conversation.phone
    ).order_by(db_models.ConversationMessageDB.id.asc()).all()
    sender_roles = {"customer": "user", "staff": "staff", "system": "system"}
    for item in human_messages:
        full_history.append({
            "role": sender_roles.get(item.sender_type, item.sender_type),
            "content": item.content,
            "sender_name": item.sender_name,
            "created_at": item.created_at.isoformat() if item.created_at else None,
        })
    if human_messages:
        db.query(db_models.ConversationMessageDB).filter_by(
            conversation_phone=conversation.phone
        ).delete(synchronize_session=False)
    full_history = full_history[-200:]
    history = full_history[-12:]

    rows = db.query(db_models.ProductDB).options(load_only(
        db_models.ProductDB.id, db_models.ProductDB.name, db_models.ProductDB.description,
        db_models.ProductDB.price, db_models.ProductDB.available, db_models.ProductDB.image_url,
        db_models.ProductDB.category,
    )).filter_by(restaurant_id=restaurant.id, deleted_at=None).order_by(db_models.ProductDB.name.asc()).all()
    products = [
        {
            "id": product.id, "name": product.name, "description": product.description or "",
            "price": product.price, "available": bool(product.available), "image_url": product.image_url,
            "category": product.category or "",
        }
        for product in rows
    ]

    order_context = None
    if payload.tracking_token:
        order = find_order(db, payload.tracking_token, restaurant.id)
        if order:
            advance_order(db, order)
            order_context = {
                "status": order.status, "payment_status": order.payment_status, "total": order.total,
            }

    popularity = None
    words = normalize(payload.message).split()
    if detect_intent(payload.message) == "recommend" and (
        "popular" in words or "populares" in words or "vendido" in words or "vendidos" in words
    ):
        sales = db.query(
            db_models.OrderItemDB.product_id, func.sum(db_models.OrderItemDB.quantity)
        ).join(db_models.OrderDB, db_models.OrderDB.id == db_models.OrderItemDB.order_id).filter(
            db_models.OrderDB.restaurant_id == restaurant.id,
            db_models.OrderDB.payment_status == "approved",
            db_models.OrderDB.status != "cancelado",
        ).group_by(db_models.OrderItemDB.product_id).all()
        product_ids = {product["id"] for product in products}
        popularity = {product_id: total for product_id, total in sales
                      if product_id in product_ids and total is not None and total > 0}

    result = respond(
        payload.message, {"name": restaurant.name, "business_type": restaurant.business_type,
                          "description": restaurant.description}, products,
        [item.model_dump() for item in payload.cart or []], order_context,
        history, product_id=payload.product_id, popularity=popularity,
    )
    if result.needs_human:
        conversation.needs_human = True
        conversation.assigned_staff_id = None
        conversation.handoff_reason = "El cliente solicitó atención humana desde el sitio web"
    full_history.extend([
        {"role": "user", "content": payload.message},
        {"role": "assistant", "content": result.reply},
    ])
    conversation.messages_json = json.dumps(full_history[-200:], ensure_ascii=False)
    db.commit()
    return ChatResponse(
        reply=result.reply, session_id=session_id, needs_human=result.needs_human,
        response_type=result.response_type, products=result.products,
        actions=result.actions, cart_action=result.cart_action,
    )


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db)):
    return process_chat(payload, db)


@router.post("/stream")
def stream_chat(payload: ChatRequest, db: Session = Depends(get_db)):
    result = process_chat(payload, db)

    def events():
        yield f"event: chunk\ndata: {json.dumps({'text': result.reply}, ensure_ascii=False)}\n\n"
        data = result.model_dump(mode="json")
        data["request_id"] = token_urlsafe(8)
        yield f"event: done\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        events(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
    )
