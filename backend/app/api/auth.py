# backend/app/api/auth.py
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.auth import create_access_token, verify_password, hash_password
from app.models.setting import Setting

router = APIRouter(prefix="/api/auth", tags=["auth"])

class LoginRequest(BaseModel):
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    """管理员登录"""
    # 从设置表获取密码哈希
    result = await db.execute(select(Setting).where(Setting.key == "admin_password_hash"))
    setting = result.scalar_one_or_none()

    if not setting or not verify_password(data.password, setting.value):
        raise HTTPException(status_code=401, detail="Invalid password")

    token = create_access_token({"sub": "admin"})
    return TokenResponse(access_token=token)

@router.post("/setup")
async def setup_admin(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    """初始设置管理员密码（只能设置一次）"""
    result = await db.execute(select(Setting).where(Setting.key == "admin_password_hash"))
    existing = result.scalar_one_or_none()

    if existing:
        raise HTTPException(status_code=400, detail="Admin password already set")

    hashed = hash_password(data.password)
    setting = Setting(key="admin_password_hash", value=hashed)
    db.add(setting)
    await db.commit()

    return {"message": "Admin password set successfully"}