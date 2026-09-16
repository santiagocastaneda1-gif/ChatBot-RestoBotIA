"""
Webhook de WhatsApp. Ahora delega toda la lógica de conversación en
app.services.conversation_service, que mantiene el estado por cliente
(HU-01, HU-02, RF02, RF03, RF05).
"""
from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.database import get_db
from app.services.conversation_service import handle_incoming_message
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
async def receive_message(request: Request, db: Session = Depends(get_db)):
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

    bot_reply = handle_incoming_message(db, from_phone, text)
    send_whatsapp_message(from_phone, bot_reply.text)

    return {"status": "processed", "needs_human": bot_reply.needs_human}
