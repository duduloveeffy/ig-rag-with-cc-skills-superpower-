# backend/app/api/keywords.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from uuid import UUID

from app.core.database import get_db
from app.models.keyword import Keyword
from app.schemas.keyword import KeywordCreate, KeywordUpdate, KeywordResponse

router = APIRouter(prefix="/api/keywords", tags=["keywords"])

@router.get("/", response_model=List[KeywordResponse])
async def list_keywords(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Keyword).order_by(Keyword.priority.desc()))
    return result.scalars().all()

@router.post("/", response_model=KeywordResponse, status_code=status.HTTP_201_CREATED)
async def create_keyword(data: KeywordCreate, db: AsyncSession = Depends(get_db)):
    keyword = Keyword(**data.model_dump())
    db.add(keyword)
    await db.commit()
    await db.refresh(keyword)
    return keyword

@router.put("/{keyword_id}", response_model=KeywordResponse)
async def update_keyword(keyword_id: UUID, data: KeywordUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Keyword).where(Keyword.id == keyword_id))
    keyword = result.scalar_one_or_none()
    if not keyword:
        raise HTTPException(status_code=404, detail="Keyword not found")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(keyword, key, value)

    await db.commit()
    await db.refresh(keyword)
    return keyword

@router.delete("/{keyword_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_keyword(keyword_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Keyword).where(Keyword.id == keyword_id))
    keyword = result.scalar_one_or_none()
    if not keyword:
        raise HTTPException(status_code=404, detail="Keyword not found")

    await db.delete(keyword)
    await db.commit()