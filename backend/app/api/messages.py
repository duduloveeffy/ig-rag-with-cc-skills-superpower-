from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from typing import List, Optional

from app.core.database import get_db
from app.models.message import Message
from app.schemas.message import MessageResponse, ConversationResponse

router = APIRouter(prefix="/api/messages", tags=["messages"])

@router.get("/", response_model=List[MessageResponse])
async def list_messages(
    ig_user_id: Optional[str] = Query(None),
    limit: int = Query(50, le=100),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db)
):
    """获取消息列表"""
    query = select(Message).order_by(desc(Message.created_at)).limit(limit).offset(offset)

    if ig_user_id:
        query = query.where(Message.ig_user_id == ig_user_id)

    result = await db.execute(query)
    return result.scalars().all()

@router.get("/conversations", response_model=List[ConversationResponse])
async def list_conversations(
    limit: int = Query(20, le=50),
    db: AsyncSession = Depends(get_db)
):
    """获取对话列表（按用户分组）"""
    # 按用户分组，获取最新消息
    subquery = (
        select(
            Message.ig_user_id,
            func.max(Message.created_at).label("last_time")
        )
        .group_by(Message.ig_user_id)
        .subquery()
    )

    query = (
        select(
            Message.ig_user_id,
            Message.ig_username,
            Message.content.label("last_message"),
            Message.created_at.label("last_message_time"),
            func.count().over(partition_by=Message.ig_user_id).label("message_count")
        )
        .join(subquery, (Message.ig_user_id == subquery.c.ig_user_id) &
              (Message.created_at == subquery.c.last_time))
        .order_by(desc(Message.created_at))
        .limit(limit)
    )

    result = await db.execute(query)
    rows = result.all()

    return [
        ConversationResponse(
            ig_user_id=row.ig_user_id,
            ig_username=row.ig_username,
            last_message=row.last_message,
            last_message_time=row.last_message_time,
            message_count=row.message_count
        )
        for row in rows
    ]