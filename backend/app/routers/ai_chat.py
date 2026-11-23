import json
import logging
import time
from secrets import token_urlsafe

import requests
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import db_models
from app.models.database import get_db

router = APIRouter(prefix="/public/chat", tags=["public-chat"])
logger = logging.getLogger("restobot.ai")

MAX_OPENAI_ATTEMPTS = 3


def parse_retry_after(response: requests.Response) -> float:
    header = response.headers.get("Retry-After")
    if not header:
        return 0
    try:
        return max(0, min(float(header), 30))
    except (TypeError, ValueError):
        return 0


def openai_error_detail(http_status: int, error_code: str, error_type: str) -> str:
    if http_status == 401:
        return "La clave de OpenAI no es válida o no está autorizada."
    if http_status == 429:
        if error_code in ("insufficient_quota", "credit_balance_exhausted"):
            return "El proveedor de IA no tiene crédito disponible; revisa la facturación de la cuenta."
        if error_code == "server_is_overloaded":
            return "OpenAI está temporalmente sobrecargado. Intenta nuevamente en unos segundos."
        if error_code == "rate_limit_exceeded":
            return "Se alcanzó temporalmente el límite de solicitudes de OpenAI. Intenta nuevamente."
        return "Se alcanzó temporalmente un límite de OpenAI. Intenta nuevamente."
    if http_status in (500, 502, 503, 504):
        return "OpenAI está temporalmente indisponible. Intenta nuevamente en unos segundos."
    if error_code in ("model_not_found", "invalid_model"):
        return "El modelo configurado no está disponible para esta cuenta."
    if error_type == "invalid_request_error":
        return "La solicitud al proveedor de IA contiene parámetros no válidos."
    if http_status == 400:
        return "OpenAI rechazó los parámetros de la solicitud."
    return "OpenAI rechazó la solicitud."


class ChatRequest(BaseModel):
    restaurant_id: int
    message: str = Field(min_length=1, max_length=2000)
    session_id: str | None = Field(default=None, max_length=128)
    tracking_token: str | None = Field(default=None, max_length=128)


class ChatResponse(BaseModel):
    reply: str
    session_id: str
    needs_human: bool = False


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db)):
    restaurant = db.query(db_models.RestaurantDB).filter_by(
        id=payload.restaurant_id, is_active=True
    ).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurante no disponible")

    session_id = payload.session_id or token_urlsafe(24)
    conversation = db.query(db_models.ConversationStateDB).filter_by(
        session_id=session_id, restaurant_id=restaurant.id
    ).first()

    if not conversation:
        conversation = db_models.ConversationStateDB(
            phone=f"web:{session_id}",
            restaurant_id=restaurant.id,
            session_id=session_id,
            state="idle",
            cart_json="[]",
            messages_json="[]",
            needs_human=False,
        )
        db.add(conversation)
        db.flush()

    history = json.loads(conversation.messages_json or "[]")
    history = history[-12:]
    products = db.query(db_models.ProductDB).filter_by(
        restaurant_id=restaurant.id
    ).order_by(db_models.ProductDB.name.asc()).all()
    menu_context = [
        {
            "name": p.name,
            "description": p.description or "",
            "price": p.price,
            "available": p.available,
        }
        for p in products
    ]
    order_context = None
    if payload.tracking_token:
        order = db.query(db_models.OrderDB).filter_by(
            tracking_token=payload.tracking_token,
            restaurant_id=restaurant.id,
        ).first()
        if order:
            order_context = {
                "status": order.status,
                "payment_status": order.payment_status,
                "total": order.total,
                "customer_confirmed": order.customer_confirmed,
            }

    if not settings.OPENAI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="El asistente de IA no está configurado. Falta OPENAI_API_KEY.",
        )

    system_prompt = (
        "Eres el asistente de atención de un restaurante. Responde en español de forma breve y natural. "
        "Solo puedes usar la información real proporcionada. Nunca inventes productos, precios, "
        "promociones, horarios, disponibilidad ni estados de pedidos. "
        "Si falta información, dilo claramente. Para consultas sobre un pedido usa "
        "la opción segura de seguimiento y no solicites datos privados salvo el token del pedido."
        f"\nRestaurante: {restaurant.name}"
        f"\nTipo: {restaurant.business_type}"
        f"\nDescripción disponible: {restaurant.description or 'No proporcionada'}"
        f"\nMenú real: {json.dumps(menu_context, ensure_ascii=False)}"
        + (
            f"\nEstado real del pedido: {json.dumps(order_context, ensure_ascii=False)}"
            if order_context
            else "\nEstado del pedido: no proporcionado o token no válido"
        )
    )

    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(history)
    messages.append({"role": "user", "content": payload.message})

    response = None
    for attempt in range(MAX_OPENAI_ATTEMPTS):
        try:
            response = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.OPENAI_MODEL,
                    "messages": messages,
                    "temperature": 0.2,
                    "max_tokens": 500,
                },
                timeout=30,
            )
        except requests.RequestException as exc:
            if attempt < MAX_OPENAI_ATTEMPTS - 1:
                time.sleep(min(2 ** attempt, 8))
                continue
            logger.error(
                "OpenAI transport failure attempt=%s error=%s",
                attempt + 1,
                exc.__class__.__name__,
            )
            raise HTTPException(
                status_code=502,
                detail="No fue posible contactar al proveedor de IA.",
            ) from exc

        if response.status_code == 200:
            break

        try:
            provider_error = response.json()
            error = provider_error.get("error", {})
        except ValueError:
            error = {}
        error_code = error.get("code") or "unknown"
        error_type = error.get("type") or "unknown"
        error_message = error.get("message") or "OpenAI returned an unknown error"

        logger.warning(
            "OpenAI request failed http_status=%s error_code=%s error_type=%s error_message=%s",
            response.status_code,
            error_code,
            error_type,
            error_message,
        )

        is_temporary = (
            response.status_code in (500, 502, 503, 504)
            or (
                response.status_code == 429
                and error_code in ("rate_limit_exceeded", "server_is_overloaded")
            )
        )
        if is_temporary and attempt < MAX_OPENAI_ATTEMPTS - 1:
            retry_after = parse_retry_after(response)
            delay = retry_after if retry_after > 0 else min(2 ** attempt, 8)
            time.sleep(delay)
            continue

        raise HTTPException(
            status_code=502,
            detail=openai_error_detail(
                response.status_code,
                error_code,
                error_type,
            ),
        )

    if response is None or response.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail="OpenAI no pudo completar la solicitud después de los reintentos.",
        )

    reply = response.json()["choices"][0]["message"]["content"].strip()

    normalized = payload.message.lower()
    needs_human = any(word in normalized for word in (
        "humano", "asesor", "persona", "hablar con alguien", "administrador",
    ))
    if needs_human:
        conversation.needs_human = True
        conversation.handoff_reason = "El cliente solicitó atención humana desde el sitio web"

    history.append({"role": "user", "content": payload.message})
    history.append({"role": "assistant", "content": reply})
    conversation.messages_json = json.dumps(history[-12:], ensure_ascii=False)
    db.commit()

    return ChatResponse(
        reply=reply,
        session_id=session_id,
        needs_human=needs_human,
    )
