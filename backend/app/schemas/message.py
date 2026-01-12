from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime
from app.models.message import Direction, ReplySource

class MessageResponse(BaseModel):
    id: UUID
    ig_user_id: str
    ig_username: Optional[str]
    direction: Direction
    content: str
    reply_source: Optional[ReplySource]
    keyword_id: Optional[UUID]
    created_at: datetime

    class Config:
        from_attributes = True

class ConversationResponse(BaseModel):
    ig_user_id: str
    ig_username: Optional[str]
    last_message: str
    last_message_time: datetime
    message_count: int