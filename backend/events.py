# events CRUD endpoints
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from .database import get_db
from .models import Event
from .schemas import EventCreate, EventOut, EventUpdate
from .security import get_current_user

router = APIRouter(prefix="/events", tags=["events"])

@router.get("", response_model=List[EventOut])
def list_events(
    start: Optional[datetime] = Query(None),
    end: Optional[datetime] = Query(None),
    db: Session = Depends(get_db),
    user = Depends(get_current_user)
):
    q = db.query(Event).filter(Event.user_id == user.id, Event.deleted_at.is_(None))
    if start is not None:
        q = q.filter(Event.end_ts >= start)
    if end is not None:
        q = q.filter(Event.start_ts <= end)
    q = q.order_by(Event.start_ts.asc())
    return q.all()

@router.post("", response_model=EventOut, status_code=201)
def create_event(payload: EventCreate, db: Session = Depends(get_db), user = Depends(get_current_user)):
    if payload.end_ts <= payload.start_ts:
        raise HTTPException(status_code=400, detail="end_ts must be later than start_ts")
    e = Event(user_id=user.id, **payload.model_dump())
    db.add(e)
    db.commit()
    db.refresh(e)
    return e

@router.put("/{event_id}", response_model=EventOut)
def update_event(event_id: int, payload: EventUpdate, db: Session = Depends(get_db), user = Depends(get_current_user)):
    e = db.query(Event).filter(Event.id == event_id, Event.user_id == user.id, Event.deleted_at.is_(None)).first()
    if not e:
        raise HTTPException(status_code=404, detail="Event not found")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(e, k, v)
    db.commit()
    db.refresh(e)
    return e

@router.delete("/{event_id}", status_code=204)
def delete_event(event_id: int, db: Session = Depends(get_db), user = Depends(get_current_user)):
    e = db.query(Event).filter(Event.id == event_id, Event.user_id == user.id, Event.deleted_at.is_(None)).first()
    if not e:
        raise HTTPException(status_code=404, detail="Event not found")
    e.deleted_at = datetime.utcnow()
    db.commit()
    return