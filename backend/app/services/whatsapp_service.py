"""
Cliente delgado sobre la WhatsApp Business Cloud API (Meta).
Aísla el resto del sistema del proveedor de mensajería.
"""
import requests

from app.core.config import settings

GRAPH_API_URL = f"https://graph.facebook.com/v19.0/{settings.WHATSAPP_PHONE_NUMBER_ID}/messages"


def send_whatsapp_message(to_phone: str, text: str) -> dict:
    """Envía un mensaje de texto simple al número indicado.

    En desarrollo (sin token real configurado) solo imprime el mensaje en
    consola para poder probar el flujo sin credenciales de Meta.
    """
    if settings.WHATSAPP_TOKEN == "CHANGE_ME":
        print(f"[WhatsApp:SIMULADO] -> {to_phone}: {text}")
        return {"simulated": True}

    headers = {
        "Authorization": f"Bearer {settings.WHATSAPP_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to_phone,
        "type": "text",
        "text": {"body": text},
    }
    response = requests.post(GRAPH_API_URL, headers=headers, json=payload, timeout=10)
    response.raise_for_status()
    return response.json()
