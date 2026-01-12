# backend/app/schemas/keyword.py
from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime
from app.models.keyword import MatchType

class KeywordCreate(BaseModel):
    keyword: str
    match_type: MatchType = MatchType.CONTAINS
    reply_content: str
    priority: int = 0

class KeywordUpdate(BaseModel):
    keyword: Optional[str] = None
    match_type: Optional[MatchType] = None
    reply_content: Optional[str] = None
    priority: Optional[int] = None
    is_active: Optional[bool] = None

class KeywordResponse(BaseModel):
    id: UUID
    keyword: str
    match_type: MatchType
    reply_content: str
    priority: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True