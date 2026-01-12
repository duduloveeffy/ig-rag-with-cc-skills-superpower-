import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, DateTime, Enum as SQLEnum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
import enum

from app.core.database import Base


class Direction(str, enum.Enum):
    IN = "in"
    OUT = "out"


class ReplySource(str, enum.Enum):
    KEYWORD = "keyword"
    GPT = "gpt"
    MANUAL = "manual"


class Message(Base):
    __tablename__ = "messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ig_user_id = Column(String(100), nullable=False, index=True)
    ig_username = Column(String(100))
    direction = Column(SQLEnum(Direction), nullable=False)
    content = Column(Text, nullable=False)
    reply_source = Column(SQLEnum(ReplySource))
    keyword_id = Column(UUID(as_uuid=True), ForeignKey("keywords.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)