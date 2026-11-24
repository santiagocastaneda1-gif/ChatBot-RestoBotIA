"""
Motor conversacional de RestoBot IA.

Convierte una serie de mensajes sueltos de WhatsApp en un flujo guiado de
pedido, sin necesitar todavía un LLM real (eso sigue siendo el TODO de
nlp_service.py). El estado de cada cliente se guarda en la tabla
conversation_states, identificado por su número de teléfono.

Flujo:
  idle -> menu_query          -> muestra menú, pasa a "ordering"
  idle -> create_order intent -> muestra menú, pasa a "ordering"
  ordering        -> agrega ítems al carrito según lo que el cliente escriba
  ordering -> "listo"/"confirmar" -> pide dirección -> "awaiting_address"
  awaiting_address -> cualquier texto -> lo toma como dirección -> "confirming"
  confirming -> "confirmar" -> crea el pedido real (RF02) -> vuelve a "idle"
  confirming -> "cancelar"  -> vacía el carrito -> vuelve a "idle"

  En cualquier estado: preguntar por el estado del pedido (RF03) o pedir un
  humano (RF05) se atiende de inmediato sin romper el flujo de armado.
"""
import json
import re
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models import db_models
from app.services.nlp_service import Intent, detect_intent


class ConvState:
    IDLE = "idle"
    ORDERING = "ordering"
    AWAITING_ADDRESS = "awaiting_address"
    CONFIRMING = "confirming"


@dataclass
class BotReply:
    text: str
    needs_human: bool = False


def handle_incoming_message(db: Session, phone: str, text: str) -> BotReply:
    convo = _get_or_create_conversation(db, phone)
    normalized = text.strip().lower()

    # --- Atajos disponibles en cualquier estado ---
    if "humano" in normalized or "asesor" in normalized or "persona" in normalized:
        convo.needs_human = True
        convo.handoff_reason = "Cliente solicitó hablar con un humano"
        db.commit()
        return BotReply(
            "Listo, un miembro del equipo va a escribirte en breve. "
            "Mientras tanto, ¿hay algo más en lo que pueda ayudarte?",
            needs_human=True,
        )

    if "estado" in normalized or "donde va" in normalized or "dónde va" in normalized:
        return BotReply(_reply_order_status(db, phone))

    # --- Máquina de estados principal ---
    if convo.state == ConvState.IDLE:
        return _handle_idle(db, convo, text)
    if convo.state == ConvState.ORDERING:
        return _handle_ordering(db, convo, text)
    if convo.state == ConvState.AWAITING_ADDRESS:
        return _handle_awaiting_address(db, convo, text)
    if convo.state == ConvState.CONFIRMING:
        return _handle_confirming(db, convo, text)

    return BotReply("Disculpa, algo salió mal. Escribe 'menú' para empezar de nuevo.")


# ---------- Estado: idle ----------
def _handle_idle(db: Session, convo, text: str) -> BotReply:
    intent = detect_intent(text)
    if intent in (Intent.menu_query, Intent.create_order):
        convo.state = ConvState.ORDERING
        db.commit()
        return BotReply(_render_menu(db) + "\n\nEscribe el número del producto y la cantidad, ej: '1x2'.")
    return BotReply(
        "¡Hola! 👋 Escribe 'menú' para ver nuestros productos o 'estado' "
        "para consultar un pedido en curso."
    )


# ---------- Estado: ordering ----------
def _handle_ordering(db: Session, convo, text: str) -> BotReply:
    normalized = text.strip().lower()
    if normalized in ("listo", "confirmar", "finalizar", "eso es todo"):
        cart = json.loads(convo.cart_json)
        if not cart:
            return BotReply("Tu carrito está vacío todavía. Escribe algo como '1x2' para agregar un producto.")
        convo.state = ConvState.AWAITING_ADDRESS
        db.commit()
        return BotReply("Perfecto. ¿Cuál es la dirección de entrega?")

    match = re.match(r"(\d+)\s*x\s*(\d+)", normalized)
    if not match:
        return BotReply(
            "No te entendí. Usa el formato 'número_producto x cantidad', "
            "ej: '2x3' para 3 unidades del producto 2. Escribe 'listo' cuando termines."
        )

    product_id, quantity = int(match.group(1)), int(match.group(2))
    product = db.query(db_models.ProductDB).filter_by(
        id=product_id, available=True, deleted_at=None
    ).first()
    if not product:
        return BotReply(f"El producto #{product_id} no existe o no está disponible ahora mismo.")

    cart = json.loads(convo.cart_json)
    cart.append({"product_id": product_id, "quantity": quantity})
    convo.cart_json = json.dumps(cart)
    db.commit()

    return BotReply(
        f"Agregado: {quantity} x {product.name}. ¿Algo más? Escribe otro producto o 'listo' para continuar."
    )


# ---------- Estado: awaiting_address ----------
def _handle_awaiting_address(db: Session, convo, text: str) -> BotReply:
    convo.delivery_address = text.strip()
    convo.state = ConvState.CONFIRMING
    db.commit()
    return BotReply(_render_summary(db, convo) + "\n\n¿Confirmas el pedido? Responde 'confirmar' o 'cancelar'.")


# ---------- Estado: confirming ----------
def _handle_confirming(db: Session, convo, text: str) -> BotReply:
    normalized = text.strip().lower()
    if normalized == "cancelar":
        _reset_conversation(convo)
        db.commit()
        return BotReply("Pedido cancelado. Escribe 'menú' cuando quieras empezar de nuevo.")

    if normalized != "confirmar":
        return BotReply("Responde 'confirmar' para crear el pedido o 'cancelar' para descartarlo.")

    cart = json.loads(convo.cart_json)
    remaining = [
        item for item in cart
        if db.query(db_models.ProductDB.id).filter_by(
            id=item["product_id"], deleted_at=None
        ).first()
    ]
    if len(remaining) != len(cart):
        convo.cart_json = json.dumps(remaining)
        convo.state = ConvState.ORDERING
        db.commit()
        return BotReply("Algunos productos ya no están disponibles y fueron retirados de tu carrito. Revisa tu pedido antes de continuar.")
    total = 0.0
    db_order = db_models.OrderDB(
        customer_phone=convo.phone,
        delivery_address=convo.delivery_address,
        status="recibido",
    )
    db.add(db_order)
    db.flush()  # para obtener db_order.id antes del commit

    for item in cart:
        product = db.query(db_models.ProductDB).filter_by(id=item["product_id"]).first()
        if product:
            total += product.price * item["quantity"]
        db.add(
            db_models.OrderItemDB(
                order_id=db_order.id, product_id=item["product_id"], quantity=item["quantity"]
            )
        )
    db_order.total = total

    _reset_conversation(convo)
    db.commit()

    return BotReply(
        f"¡Pedido #{db_order.id} confirmado! 🎉 Total: ${total:.2f}. "
        "Te avisaremos cuando esté en camino. Escribe 'estado' en cualquier momento para consultarlo."
    )


# ---------- Helpers ----------
def _get_or_create_conversation(db: Session, phone: str) -> db_models.ConversationStateDB:
    convo = db.query(db_models.ConversationStateDB).filter_by(phone=phone).first()
    if not convo:
        convo = db_models.ConversationStateDB(phone=phone, state=ConvState.IDLE, cart_json="[]")
        db.add(convo)
        db.commit()
        db.refresh(convo)
    return convo


def _reset_conversation(convo: db_models.ConversationStateDB) -> None:
    convo.state = ConvState.IDLE
    convo.cart_json = "[]"
    convo.delivery_address = None


def _render_menu(db: Session) -> str:
    products = db.query(db_models.ProductDB).filter_by(available=True, deleted_at=None).all()
    if not products:
        return "Por ahora no hay productos cargados en el menú."
    lines = ["📋 Menú:"]
    for p in products:
        lines.append(f"{p.id}. {p.name} — ${p.price:.2f}")
    return "\n".join(lines)


def _render_summary(db: Session, convo) -> str:
    cart = json.loads(convo.cart_json)
    lines = ["🧾 Resumen de tu pedido:"]
    total = 0.0
    for item in cart:
        product = db.query(db_models.ProductDB).filter_by(id=item["product_id"]).first()
        if not product:
            continue
        subtotal = product.price * item["quantity"]
        total += subtotal
        lines.append(f"- {item['quantity']} x {product.name} = ${subtotal:.2f}")
    lines.append(f"Total: ${total:.2f}")
    lines.append(f"Dirección: {convo.delivery_address}")
    return "\n".join(lines)


def _reply_order_status(db: Session, phone: str) -> str:
    """RF03: último pedido del cliente por su número de teléfono."""
    order = (
        db.query(db_models.OrderDB)
        .filter_by(customer_phone=phone)
        .order_by(db_models.OrderDB.created_at.desc())
        .first()
    )
    if not order:
        return "No encuentro pedidos recientes a tu nombre. Escribe 'menú' para hacer uno nuevo."
    return f"Tu último pedido (#{order.id}) está: {order.status.replace('_', ' ')}."
