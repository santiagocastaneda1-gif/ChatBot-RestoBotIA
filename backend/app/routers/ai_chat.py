import asyncio
import json
import logging
import time
from secrets import token_urlsafe

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from google import genai
from google.genai import errors as gemini_errors
from google.genai import types
from pydantic import BaseModel, Field
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, load_only

from app.core.config import settings
from app.models import db_models
from app.models.database import SessionLocal, get_db

router = APIRouter(prefix="/public/chat", tags=["public-chat"])
logger = logging.getLogger("restobot.ai")
logger.setLevel(logging.INFO)
if not logger.handlers:
    logger.addHandler(logging.StreamHandler())
logger.propagate = False
MAX_GEMINI_ATTEMPTS = 3


def gemini_error_detail(status_code: int, error_message: str) -> str:
    normalized = (error_message or "").lower()
    if status_code == 400 and any(token in normalized for token in (
        "api key not valid", "api_key_invalid", "invalid api key", "api key expired",
    )):
        return "La clave de Gemini no es válida o no está autorizada."
    if status_code == 401:
        return "La clave de Gemini no es válida o no está autorizada."
    if status_code == 403:
        return "La clave o el proyecto de Gemini no tiene permiso para esta solicitud."
    if status_code == 429:
        if any(token in normalized for token in (
            "billing",
            "credit",
            "limit: 0",
            "quota_exceeded",
            "perday",
            "per_day",
            "per day",
            "daily",
        )):
            return "Se agotó la cuota de Gemini. Revisa los límites y la facturación de Google."
        return "Gemini alcanzó un límite de solicitudes o cuota. Intenta nuevamente y revisa los límites si persiste."
    if status_code == 402:
        return "Se agotaron los créditos de Gemini. Revisa la facturación de Google."
    if status_code == 404:
        return "El modelo Gemini configurado no está disponible."
    if status_code == 400:
        if "model" in normalized:
            return "El modelo Gemini configurado no está disponible."
        return "Gemini rechazó los parámetros de la solicitud."
    if status_code in (500, 502, 503, 504):
        return "Gemini está temporalmente indisponible. Intenta nuevamente en unos segundos."
    return "Gemini no pudo generar una respuesta."


class ChatCartItem(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class ChatRequest(BaseModel):
    restaurant_id: int
    message: str = Field(min_length=1, max_length=2000)
    session_id: str | None = Field(default=None, max_length=128)
    tracking_token: str | None = Field(default=None, max_length=128)
    cart: list[ChatCartItem] | None = None


class ChatResponse(BaseModel):
    reply: str
    session_id: str
    needs_human: bool = False


def prepare_chat(payload: ChatRequest, db: Session, started: float, request_id: str, create_conversation: bool):
    database_started = time.perf_counter()
    restaurant = db.query(db_models.RestaurantDB).options(load_only(
        db_models.RestaurantDB.id, db_models.RestaurantDB.name,
        db_models.RestaurantDB.business_type, db_models.RestaurantDB.description,
    )).filter_by(
        id=payload.restaurant_id, is_active=True
    ).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurante no disponible")

    session_id = payload.session_id or token_urlsafe(24)
    conversation = db.query(db_models.ConversationStateDB).filter_by(
        session_id=session_id, restaurant_id=restaurant.id
    ).first()

    if not conversation and create_conversation:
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

    history = json.loads(conversation.messages_json or "[]") if conversation else []
    history = history[-12:]
    products = db.query(db_models.ProductDB).options(load_only(
        db_models.ProductDB.id, db_models.ProductDB.name, db_models.ProductDB.description,
        db_models.ProductDB.price, db_models.ProductDB.available,
    )).filter_by(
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
    cart_context = None
    if payload.cart is not None:
        products_by_id = {p.id: p for p in products}
        cart_context = []
        for item in payload.cart:
            product = products_by_id.get(item.product_id)
            cart_context.append({
                "name": product.name if product else "Producto ya no disponible en el menú",
                "quantity": item.quantity,
                "price": product.price if product else None,
                "available": product.available if product else False,
            })
    order_context = None
    if payload.tracking_token:
        order = db.query(db_models.OrderDB).options(load_only(
            db_models.OrderDB.status, db_models.OrderDB.payment_status,
            db_models.OrderDB.total, db_models.OrderDB.customer_confirmed,
        )).filter_by(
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

    prompt_started = time.perf_counter()
    logger.info("chat_stage=database request_id=%s elapsed_ms=%.1f duration_ms=%.1f",
                request_id, (prompt_started - started) * 1000,
                (prompt_started - database_started) * 1000)
    if not settings.GEMINI_API_KEY.strip():
        raise HTTPException(
            status_code=503,
            detail="El asistente de IA no está configurado. Falta GEMINI_API_KEY.",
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
            f"\nCarrito actual: {json.dumps(cart_context, ensure_ascii=False)}"
            if cart_context is not None else ""
        )
        + (
            f"\nEstado real del pedido: {json.dumps(order_context, ensure_ascii=False)}"
            if order_context
            else "\nEstado del pedido: no proporcionado o token no válido"
        )
    )

    contents = []
    for item in history:
        role = "model" if item.get("role") == "assistant" else "user"
        contents.append(types.Content(
            role=role,
            parts=[types.Part(text=item.get("content", ""))],
        ))
    contents.append(types.Content(
        role="user",
        parts=[types.Part(text=payload.message)],
    ))
    logger.info("chat_stage=prompt request_id=%s elapsed_ms=%.1f duration_ms=%.1f",
                request_id, (time.perf_counter() - started) * 1000,
                (time.perf_counter() - prompt_started) * 1000)
    return session_id, conversation, history, system_prompt, contents


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db)):
    started = time.perf_counter()
    request_id = token_urlsafe(8)
    session_id, conversation, history, system_prompt, contents = prepare_chat(
        payload, db, started, request_id, create_conversation=True
    )

    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    reply = None
    for attempt in range(MAX_GEMINI_ATTEMPTS):
        try:
            generation_config = {
                "system_instruction": system_prompt,
                "max_output_tokens": 500,
            }
            if not settings.GEMINI_MODEL.startswith("gemini-3.8-flash"):
                generation_config["temperature"] = 0.2
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=contents,
                config=types.GenerateContentConfig(**generation_config),
            )
            reply = (response.text or "").strip()
            if not reply:
                raise ValueError("Gemini returned an empty response")
            break
        except gemini_errors.APIError as exc:
            status_code = int(getattr(exc, "code", 500) or 500)
            error_message = json.dumps(exc.details, ensure_ascii=False, default=str)
            detail = gemini_error_detail(status_code, error_message)
            logger.warning(
                "Gemini request failed http_status=%s category=%s", status_code, detail
            )
            quota_exhausted = detail.startswith("Se agotó la cuota")
            temporary = status_code in (429, 500, 503, 504) and not quota_exhausted
            if temporary and attempt < MAX_GEMINI_ATTEMPTS - 1:
                time.sleep(min(2 ** attempt, 8))
                continue
            raise HTTPException(
                status_code=502,
                detail=detail,
            ) from exc
        except (httpx.RequestError, ConnectionError, TimeoutError) as exc:
            if attempt < MAX_GEMINI_ATTEMPTS - 1:
                time.sleep(min(2 ** attempt, 8))
                continue
            logger.error(
                "Gemini transport failure attempt=%s error=%s",
                attempt + 1,
                exc.__class__.__name__,
            )
            raise HTTPException(
                status_code=502,
                detail="No fue posible contactar a Gemini.",
            ) from exc
        except ValueError as exc:
            logger.error("Gemini returned an invalid response error=%s", exc.__class__.__name__)
            raise HTTPException(
                status_code=502,
                detail="Gemini devolvió una respuesta inválida.",
            ) from exc

    if not reply:
        raise HTTPException(
            status_code=502,
            detail="Gemini no pudo completar la solicitud después de los reintentos.",
        )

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


def save_streamed_reply(payload: ChatRequest, session_id: str, reply: str) -> bool:
    with SessionLocal() as db:
        conversation = db.query(db_models.ConversationStateDB).filter_by(
            session_id=session_id, restaurant_id=payload.restaurant_id
        ).first()
        if not conversation:
            conversation = db_models.ConversationStateDB(
                phone=f"web:{session_id}", restaurant_id=payload.restaurant_id,
                session_id=session_id, state="idle", cart_json="[]",
                messages_json="[]", needs_human=False,
            )
            db.add(conversation)

        history = json.loads(conversation.messages_json or "[]")
        history.extend([
            {"role": "user", "content": payload.message},
            {"role": "assistant", "content": reply},
        ])
        conversation.messages_json = json.dumps(history[-12:], ensure_ascii=False)
        needs_human = any(word in payload.message.lower() for word in (
            "humano", "asesor", "persona", "hablar con alguien", "administrador",
        ))
        if needs_human:
            conversation.needs_human = True
            conversation.handoff_reason = "El cliente solicitó atención humana desde el sitio web"
        db.commit()
        return needs_human


def sse_event(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/stream")
def stream_chat(payload: ChatRequest, db: Session = Depends(get_db)):
    started = time.perf_counter()
    request_id = token_urlsafe(8)
    logger.info("chat_stage=received request_id=%s", request_id)
    session_id, _, _, system_prompt, contents = prepare_chat(
        payload, db, started, request_id, create_conversation=False
    )

    async def events():
        chunks = []
        gemini_started = time.perf_counter()
        try:
            config = types.GenerateContentConfig(
                system_instruction=system_prompt,
                max_output_tokens=500,
                **(
                    {"thinking_config": types.ThinkingConfig(thinking_level="low")}
                    if settings.GEMINI_MODEL.startswith("gemini-3.8-flash")
                    else {"temperature": 0.2}
                ),
            )
            client = genai.Client(
                api_key=settings.GEMINI_API_KEY,
                http_options=types.HttpOptions(
                    timeout=60000,
                    retry_options=types.HttpRetryOptions(attempts=1)
                ),
            )
            try:
                async with client.aio as async_client:
                    stream = await async_client.models.generate_content_stream(
                        model=settings.GEMINI_MODEL, contents=contents, config=config
                    )
                    try:
                        async for part in stream:
                            text = part.text
                            if not text:
                                continue
                            if not chunks:
                                logger.info(
                                    "chat_stage=first_chunk request_id=%s elapsed_ms=%.1f gemini_ms=%.1f",
                                    request_id,
                                    (time.perf_counter() - started) * 1000,
                                    (time.perf_counter() - gemini_started) * 1000,
                                )
                            chunks.append(text)
                            yield sse_event("chunk", {"text": text})
                    finally:
                        await stream.aclose()
            finally:
                client.close()
            logger.info("chat_stage=gemini_complete request_id=%s elapsed_ms=%.1f gemini_ms=%.1f",
                        request_id, (time.perf_counter() - started) * 1000,
                        (time.perf_counter() - gemini_started) * 1000)
            reply = "".join(chunks).strip()
            if not reply:
                raise ValueError("Empty Gemini response")
            needs_human = await run_in_threadpool(save_streamed_reply, payload, session_id, reply)
            yield sse_event("done", {"session_id": session_id, "needs_human": needs_human,
                                     "request_id": request_id})
            logger.info("chat_stage=response_complete request_id=%s elapsed_ms=%.1f",
                        request_id, (time.perf_counter() - started) * 1000)
        except asyncio.CancelledError:
            logger.info("chat_stage=cancelled request_id=%s elapsed_ms=%.1f",
                        request_id, (time.perf_counter() - started) * 1000)
            raise
        except gemini_errors.APIError as exc:
            status_code = int(exc.code or 500)
            detail = gemini_error_detail(status_code, json.dumps(exc.details, ensure_ascii=False, default=str))
            logger.warning("Gemini stream failed http_status=%s category=%s", status_code, detail)
            yield sse_event("error", {"detail": detail})
        except (httpx.RequestError, ConnectionError, TimeoutError) as exc:
            logger.warning("Gemini stream transport failure error=%s", type(exc).__name__)
            yield sse_event("error", {"detail": "No fue posible contactar a Gemini."})
        except ValueError:
            logger.warning("Gemini returned an invalid stream response")
            yield sse_event("error", {"detail": "Gemini devolvió una respuesta inválida."})
        except SQLAlchemyError as exc:
            logger.error("Chat persistence failed error=%s", type(exc).__name__)
            yield sse_event("error", {"detail": "No fue posible completar la respuesta. Intenta nuevamente."})

    return StreamingResponse(
        events(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
    )
