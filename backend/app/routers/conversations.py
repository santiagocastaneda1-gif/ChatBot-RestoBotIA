"""RF05: cola de conversaciones que el bot derivó a un humano."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_role
from app.models import db_models
from app.models.database import get_db

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("/handoff-queue", dependencies=[Depends(get_current_user)])
def list_handoff_queue(user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Conversaciones marcadas por el bot como needs_human=True."""
    convos = db.query(db_models.ConversationStateDB).filter_by(
        needs_human=True, restaurant_id=user.restaurant_id
    ).all()
    return [
        {
            "phone": c.phone,
            "reason": c.handoff_reason,
            "updated_at": c.updated_at,
        }
        for c in convos
    ]


@router.post("/{phone}/resolve", dependencies=[Depends(require_role("admin"))])
def resolve_handoff(phone: str, user: db_models.UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Solo un admin puede marcar la conversación como atendida."""
    convo = db.query(db_models.ConversationStateDB).filter_by(
        phone=phone, restaurant_id=user.restaurant_id
    ).first()
    if not convo:
        raise HTTPException(status_code=404, detail="Conversación no encontrada")
    convo.needs_human = False
    convo.handoff_reason = None
    db.commit()
    return {"status": "resolved", "phone": phone}
