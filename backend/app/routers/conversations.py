"""Atención humana: bandeja del restaurante y chat privado cliente-equipo."""
import json
import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_role
from app.models import db_models
from app.models.database import get_db

router = APIRouter(prefix="/conversations", tags=["conversations"])
STAFF_ACCESS = require_role("admin", "staff")
SESSION_PATTERN = re.compile(r"^[A-Za-z0-9_-]{32,128}$")


class MessagePayload(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


def _load_messages(db: Session, conversation: db_models.ConversationStateDB) -> list[dict]:
    try:
        history = json.loads(conversation.messages_json or "[]")
    except (TypeError, json.JSONDecodeError):
        history = []
    if not isinstance(history, list):
        history = []
    messages = list(history)
    rows = db.query(db_models.ConversationMessageDB).filter_by(
        conversation_phone=conversation.phone
    ).order_by(db_models.ConversationMessageDB.id.asc()).all()
    role_map = {"customer": "user", "staff": "staff", "system": "system"}
    messages.extend({
        "role": role_map.get(row.sender_type, row.sender_type),
        "content": row.content,
        "sender_name": row.sender_name,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    } for row in rows)
    return messages


def _append_message(db: Session, conversation, sender_type: str, content: str, sender_name: str | None = None):
    message = db_models.ConversationMessageDB(
        conversation_phone=conversation.phone,
        sender_type=sender_type,
        sender_name=sender_name,
        content=content.strip(),
    )
    db.add(message)
    conversation.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    return message


def _public_message(message: dict, index: int) -> dict:
    role = message.get("role", "assistant")
    return {
        "id": f"{index}-{message.get('created_at', '')}",
        "role": role,
        "content": message.get("content", ""),
        "sender_name": message.get("sender_name"),
        "created_at": message.get("created_at"),
    }


def _get_public_conversation(db: Session, session_id: str):
    if not SESSION_PATTERN.fullmatch(session_id):
        raise HTTPException(status_code=404, detail="Conversación no encontrada")
    conversation = db.query(db_models.ConversationStateDB).filter_by(session_id=session_id).first()
    if not conversation or not conversation.phone.startswith("web:"):
        raise HTTPException(status_code=404, detail="Conversación no encontrada")
    return conversation


def _get_staff_conversation(db: Session, session_id: str, user: db_models.UserDB):
    if not SESSION_PATTERN.fullmatch(session_id):
        raise HTTPException(status_code=404, detail="Conversación no encontrada")
    conversation = db.query(db_models.ConversationStateDB).filter_by(
        session_id=session_id, restaurant_id=user.restaurant_id
    ).first()
    if not conversation or not conversation.phone.startswith("web:"):
        raise HTTPException(status_code=404, detail="Conversación no encontrada")
    return conversation


@router.get("/public/{session_id}")
def get_public_conversation(session_id: str, db: Session = Depends(get_db)):
    """El token de sesión del navegador autoriza únicamente su propia conversación."""
    conversation = _get_public_conversation(db, session_id)
    messages = _load_messages(db, conversation)
    return {
        "session_id": session_id,
        "needs_human": bool(conversation.needs_human),
        "assigned": conversation.assigned_staff_id is not None,
        "messages": [_public_message(item, index) for index, item in enumerate(messages)],
    }


@router.post("/public/{session_id}/messages")
def send_public_message(session_id: str, payload: MessagePayload, db: Session = Depends(get_db)):
    conversation = _get_public_conversation(db, session_id)
    if not conversation.needs_human:
        raise HTTPException(status_code=409, detail="La atención humana no está activa")
    _append_message(db, conversation, "customer", payload.content)
    db.commit()
    return {"status": "sent"}


@router.get("/inbox", dependencies=[Depends(STAFF_ACCESS)])
def get_inbox(user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    conversations = db.query(db_models.ConversationStateDB).filter_by(
        restaurant_id=user.restaurant_id, needs_human=True
    ).order_by(db_models.ConversationStateDB.updated_at.desc()).all()
    staff_ids = {item.assigned_staff_id for item in conversations if item.assigned_staff_id}
    staff = {}
    if staff_ids:
        staff = {
            item.id: (item.full_name or item.username)
            for item in db.query(db_models.UserDB).filter(db_models.UserDB.id.in_(staff_ids)).all()
        }
    result = []
    for conversation in conversations:
        messages = _load_messages(db, conversation)
        last = messages[-1] if messages else {}
        result.append({
            "session_id": conversation.session_id,
            "customer": "Cliente web",
            "reason": conversation.handoff_reason or "Solicitó atención humana",
            "updated_at": conversation.updated_at,
            "assigned_staff_id": conversation.assigned_staff_id,
            "assigned_staff": staff.get(conversation.assigned_staff_id),
            "last_message": last.get("content", "Aún no hay mensajes"),
            "last_sender": last.get("role", "assistant"),
            "message_count": len(messages),
        })
    return result


@router.get("/handoff-queue", dependencies=[Depends(STAFF_ACCESS)])
def list_handoff_queue(user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Ruta compatible con la bandeja anterior."""
    return get_inbox(user=user, db=db)


@router.get("/{session_id}/messages", dependencies=[Depends(STAFF_ACCESS)])
def get_staff_messages(session_id: str, user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    conversation = _get_staff_conversation(db, session_id, user)
    messages = _load_messages(db, conversation)
    return {
        "session_id": session_id,
        "needs_human": bool(conversation.needs_human),
        "assigned_staff_id": conversation.assigned_staff_id,
        "messages": [_public_message(item, index) for index, item in enumerate(messages)],
    }


@router.post("/{session_id}/claim", dependencies=[Depends(STAFF_ACCESS)])
def claim_conversation(session_id: str, user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    conversation = _get_staff_conversation(db, session_id, user)
    if not conversation.needs_human:
        raise HTTPException(status_code=409, detail="La conversación ya está cerrada")
    if conversation.assigned_staff_id not in (None, user.id):
        raise HTTPException(status_code=409, detail="Otro empleado ya tomó esta conversación")
    conversation.assigned_staff_id = user.id
    db.commit()
    return {"status": "claimed", "assigned_staff_id": user.id}


@router.post("/{session_id}/messages", dependencies=[Depends(STAFF_ACCESS)])
def send_staff_message(session_id: str, payload: MessagePayload, user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    conversation = _get_staff_conversation(db, session_id, user)
    if not conversation.needs_human:
        raise HTTPException(status_code=409, detail="La conversación ya está cerrada")
    if conversation.assigned_staff_id not in (None, user.id):
        raise HTTPException(status_code=409, detail="Otro empleado está atendiendo esta conversación")
    conversation.assigned_staff_id = user.id
    _append_message(db, conversation, "staff", payload.content, user.full_name or user.username)
    db.commit()
    return {"status": "sent"}


@router.post("/{session_id}/close", dependencies=[Depends(STAFF_ACCESS)])
def close_conversation(session_id: str, user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    conversation = _get_staff_conversation(db, session_id, user)
    if conversation.assigned_staff_id not in (None, user.id) and user.role != "admin":
        raise HTTPException(status_code=403, detail="Esta conversación está asignada a otro empleado")
    _append_message(db, conversation, "system", "La atención humana ha finalizado. Puedes volver a conversar con el asistente.")
    conversation.needs_human = False
    conversation.handoff_reason = None
    conversation.assigned_staff_id = None
    db.commit()
    return {"status": "closed"}


@router.post("/{phone}/resolve", dependencies=[Depends(require_role("admin"))])
def resolve_handoff(phone: str, user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Compatibilidad con conversaciones antiguas identificadas por teléfono."""
    convo = db.query(db_models.ConversationStateDB).filter_by(
        phone=phone, restaurant_id=user.restaurant_id
    ).first()
    if not convo:
        raise HTTPException(status_code=404, detail="Conversación no encontrada")
    convo.needs_human = False
    convo.handoff_reason = None
    convo.assigned_staff_id = None
    db.commit()
    return {"status": "resolved", "phone": phone}
