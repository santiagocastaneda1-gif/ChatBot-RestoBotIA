"""RF05: cola de conversaciones que el bot derivó a un humano."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.models import db_models
from app.models.database import get_db

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("/handoff-queue")
def list_handoff_queue(db: Session = Depends(get_db)):
    """Conversaciones marcadas por el bot como needs_human=True."""
    convos = db.query(db_models.ConversationStateDB).filter_by(needs_human=True).all()
    return [
        {
            "phone": c.phone,
            "reason": c.handoff_reason,
            "updated_at": c.updated_at,
        }
        for c in convos
    ]


@router.post("/{phone}/resolve")
def resolve_handoff(phone: str, db: Session = Depends(get_db)):
    """El administrador marca la conversación como atendida."""
    convo = db.query(db_models.ConversationStateDB).filter_by(phone=phone).first()
    if not convo:
        raise HTTPException(status_code=404, detail="Conversación no encontrada")
    convo.needs_human = False
    convo.handoff_reason = None
    db.commit()
    return {"status": "resolved", "phone": phone}
