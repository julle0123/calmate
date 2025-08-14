# Pydantic schemas
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Literal
from datetime import datetime

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    nickname: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class EventBase(BaseModel):
    title: str
    start_ts: datetime
    end_ts: datetime
    location: Optional[str] = None
    priority: Literal["low", "normal", "high"] = "normal"
    labels: Optional[dict] = None
    pinned: bool = False

class EventCreate(EventBase):
    pass

class EventUpdate(BaseModel):
    title: Optional[str] = None
    start_ts: Optional[datetime] = None
    end_ts: Optional[datetime] = None
    location: Optional[str] = None
    priority: Optional[Literal["low", "normal", "high"]] = None
    labels: Optional[dict] = None
    pinned: Optional[bool] = None

class EventOut(EventBase):
    id: int

    class Config:
        from_attributes = True

class ChatRequest(BaseModel):
    query: str

class ChatResponse(BaseModel):
    answer: str