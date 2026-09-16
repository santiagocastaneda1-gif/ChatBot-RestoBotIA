"""
Motor de intención del chatbot.

Por ahora es un stub por palabras clave para poder probar el flujo
end-to-end (webhook -> intención -> respuesta) sin depender todavía de un
LLM/NLP real. Esta es justo la primera "duda a validar" del Entregable 4:
qué motor de NLP/LLM se usará y si la conversación será de texto libre o
por menús de botones.

Cuando se decida el proveedor (Claude, OpenAI, un modelo local, etc.), se
reemplaza la función `detect_intent` por la llamada real, manteniendo la
misma firma para no romper el router de WhatsApp.
"""
from enum import Enum


class Intent(str, Enum):
    menu_query = "menu_query"
    create_order = "create_order"
    order_status = "order_status"
    human_handoff = "human_handoff"
    unknown = "unknown"


_KEYWORDS = {
    Intent.menu_query: ["menu", "menú", "precio", "horario", "carta"],
    Intent.create_order: ["pedido", "pedir", "quiero", "ordenar", "domicilio"],
    Intent.order_status: ["estado", "donde va", "dónde va", "seguimiento", "llega"],
    Intent.human_handoff: ["humano", "asesor", "persona", "hablar con alguien"],
}


def detect_intent(text: str) -> Intent:
    normalized = text.lower()
    for intent, keywords in _KEYWORDS.items():
        if any(kw in normalized for kw in keywords):
            return intent
    # RF05: si no se reconoce la intención, se debe derivar a un humano
    return Intent.unknown
