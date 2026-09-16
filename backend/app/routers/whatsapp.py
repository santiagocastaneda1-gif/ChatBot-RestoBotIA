"""
Webhook de WhatsApp. Cubre HU-01 (consulta de menú) y el enrutamiento hacia
HU-02 (crear pedido) y RF05 (derivación a humano) según la intención
detectada por app.services.nlp_service.
"""
from fastapi import APIRouter, Query, Request, Response

from app.core.config import settings
from app.services.nlp_service import Intent, detect_intent
from app.services.whatsapp_service import send_whatsapp_message

router = APIRouter(prefix="/webhook", tags=["whatsapp"])


@router.get("")
def verify_webhook(
    hub_mode: str = Query(alias="hub.mode", default=""),
    hub_challenge: str = Query(alias="hub.challenge", default=""),
    hub_verify_token: str = Query(alias="hub.verify_token", default=""),
):
    """Meta llama a este endpoint una sola vez al configurar el webhook."""
    if hub_mode == "subscribe" and hub_verify_token == settings.WHATSAPP_VERIFY_TOKEN:
        return Response(content=hub_challenge, media_type="text/plain")
    return Response(status_code=403)


@router.post("")
async def receive_message(request: Request):
    """Recibe eventos de mensajes entrantes de la WhatsApp Cloud API."""
    payload = await request.json()

    try:
        entry = payload["entry"][0]["changes"][0]["value"]
        message = entry["messages"][0]
        from_phone = message["from"]
        text = message.get("text", {}).get("body", "")
    except (KeyError, IndexError):
        # Eventos que no son mensajes de texto (status updates, etc.)
        return {"status": "ignored"}

    intent = detect_intent(text)
    reply = _build_reply(intent, text)
    send_whatsapp_message(from_phone, reply)

    return {"status": "processed", "intent": intent}


def _build_reply(intent: Intent, original_text: str) -> str:
    """Respuesta inicial según intención. TODO: reemplazar por integración
    real con menu.py / orders.py una vez definida la persistencia (ver
    Entregable 4, punto 6, sobre PostgreSQL vs MongoDB)."""
    if intent == Intent.menu_query:
        return (
            f"¡Hola! Este es el menú de {settings.RESTAURANT_NAME} "
            "(placeholder: conectar con GET /menu)."
        )
    if intent == Intent.create_order:
        return "Perfecto, cuéntame qué productos y cantidades quieres pedir."
    if intent == Intent.order_status:
        return "Dame un momento, reviso el estado de tu pedido."
    if intent == Intent.human_handoff:
        return "Entendido, te conecto con un miembro del equipo (RF05)."
    return (
        "No logré entender tu mensaje, te voy a comunicar con un asesor "
        "humano para ayudarte mejor."
    )
