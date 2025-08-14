from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from .database import get_db
from .models import ChatLog, Event
from .schemas import ChatRequest, ChatResponse
from .security import get_current_user
from . import llm

router = APIRouter(prefix="/chat", tags=["chat"])

def build_context(user_id: int, db: Session) -> str:
    now = datetime.utcnow()
    week = db.query(Event).filter(
        Event.user_id == user_id,
        Event.deleted_at.is_(None),
        Event.start_ts >= now - timedelta(days=1),
        Event.start_ts <= now + timedelta(days=7)
    ).order_by(Event.start_ts.asc()).all()
    lines = [f"- {e.title} ({e.start_ts:%Y-%m-%d %H:%M} ~ {e.end_ts:%H:%M}) @ {e.location or ''}" for e in week]
    return "\n".join(lines)

@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db), user = Depends(get_current_user)):
    context = build_context(user.id, db)
    answer = llm.generate(payload.query, context=context)
    db.add_all([
        ChatLog(user_id=user.id, role="user", message=payload.query),
        ChatLog(user_id=user.id, role="assistant", message=answer),
    ])
    db.commit()
    return ChatResponse(answer=answer)