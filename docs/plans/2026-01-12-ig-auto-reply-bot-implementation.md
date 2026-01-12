# Instagram 自动回复机器人实现计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 构建一个基于 Instagram Graph API 的私信自动回复机器人，支持关键词匹配 + GPT 兜底

**Architecture:** FastAPI 后端接收 Meta Webhook 推送，匹配关键词规则或调用 GPT 生成回复，通过 Graph API 发送。React 前端提供管理后台。Celery 处理异步任务。

**Tech Stack:** Python 3.11+, FastAPI, SQLAlchemy, PostgreSQL, Celery, Redis, React, Ant Design, OpenAI API

---

## Task 1: 项目初始化

**Files:**
- Create: `backend/`
- Create: `backend/requirements.txt`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/.env.example`
- Create: `frontend/`

**Step 1: 创建后端目录结构**

```bash
mkdir -p backend/app/{api,models,services,schemas}
mkdir -p backend/tests
touch backend/app/__init__.py
touch backend/app/api/__init__.py
touch backend/app/models/__init__.py
touch backend/app/services/__init__.py
touch backend/app/schemas/__init__.py
```

**Step 2: 创建 requirements.txt**

```txt
fastapi==0.109.0
uvicorn[standard]==0.27.0
sqlalchemy==2.0.25
asyncpg==0.29.0
alembic==1.13.1
pydantic==2.5.3
pydantic-settings==2.1.0
python-dotenv==1.0.0
httpx==0.26.0
openai==1.10.0
celery==5.3.6
redis==5.0.1
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
pytest==7.4.4
pytest-asyncio==0.23.3
```

**Step 3: 创建 .env.example**

```env
# Database
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/ig_bot

# Redis
REDIS_URL=redis://localhost:6379/0

# Meta/Instagram
META_APP_SECRET=your_app_secret
META_VERIFY_TOKEN=your_verify_token
INSTAGRAM_ACCESS_TOKEN=your_access_token

# OpenAI
OPENAI_API_KEY=your_openai_key

# Auth
JWT_SECRET_KEY=your_jwt_secret
```

**Step 4: 创建基础 main.py**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Instagram Auto Reply Bot",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    return {"status": "ok"}
```

**Step 5: 验证后端启动**

Run: `cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload`
Expected: Server running at http://127.0.0.1:8000

**Step 6: 创建前端项目**

```bash
cd frontend
npx create-react-app . --template typescript
npm install antd @ant-design/icons axios react-router-dom
```

**Step 7: Commit**

```bash
git add .
git commit -m "chore: initialize project structure with FastAPI and React"
```

---

## Task 2: 数据库配置和模型

**Files:**
- Create: `backend/app/core/config.py`
- Create: `backend/app/core/database.py`
- Create: `backend/app/models/keyword.py`
- Create: `backend/app/models/message.py`
- Create: `backend/app/models/setting.py`

**Step 1: 创建配置文件**

```python
# backend/app/core/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str
    REDIS_URL: str
    META_APP_SECRET: str
    META_VERIFY_TOKEN: str
    INSTAGRAM_ACCESS_TOKEN: str
    OPENAI_API_KEY: str
    JWT_SECRET_KEY: str

    class Config:
        env_file = ".env"

settings = Settings()
```

**Step 2: 创建数据库连接**

```python
# backend/app/core/database.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base

from app.core.config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=True)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
```

**Step 3: 创建 Keyword 模型**

```python
# backend/app/models/keyword.py
import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, Integer, Boolean, DateTime, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
import enum

from app.core.database import Base

class MatchType(str, enum.Enum):
    EXACT = "exact"
    CONTAINS = "contains"
    REGEX = "regex"

class Keyword(Base):
    __tablename__ = "keywords"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    keyword = Column(String(255), nullable=False, index=True)
    match_type = Column(SQLEnum(MatchType), default=MatchType.CONTAINS)
    reply_content = Column(Text, nullable=False)
    priority = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

**Step 4: 创建 Message 模型**

```python
# backend/app/models/message.py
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
```

**Step 5: 创建 Setting 模型**

```python
# backend/app/models/setting.py
from datetime import datetime
from sqlalchemy import Column, String, Text, DateTime

from app.core.database import Base

class Setting(Base):
    __tablename__ = "settings"

    key = Column(String(100), primary_key=True)
    value = Column(Text)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

**Step 6: 初始化 Alembic**

```bash
cd backend
alembic init alembic
```

修改 `alembic/env.py` 配置异步支持和模型导入。

**Step 7: 创建并运行迁移**

```bash
alembic revision --autogenerate -m "initial tables"
alembic upgrade head
```

**Step 8: Commit**

```bash
git add .
git commit -m "feat: add database models for keywords, messages and settings"
```

---

## Task 3: 关键词 CRUD API

**Files:**
- Create: `backend/app/schemas/keyword.py`
- Create: `backend/app/api/keywords.py`
- Create: `backend/tests/test_keywords.py`
- Modify: `backend/app/main.py`

**Step 1: 写 Keyword Schema 测试**

```python
# backend/tests/test_keywords.py
import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_create_keyword():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post("/api/keywords/", json={
            "keyword": "价格",
            "match_type": "contains",
            "reply_content": "我们的产品价格是...",
            "priority": 10
        })
        assert response.status_code == 201
        data = response.json()
        assert data["keyword"] == "价格"
        assert data["is_active"] == True
```

**Step 2: 运行测试确认失败**

Run: `cd backend && pytest tests/test_keywords.py -v`
Expected: FAIL (endpoint not found)

**Step 3: 创建 Keyword Schema**

```python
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
```

**Step 4: 创建 Keywords API**

```python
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
```

**Step 5: 注册路由到 main.py**

```python
# backend/app/main.py 添加
from app.api.keywords import router as keywords_router

app.include_router(keywords_router)
```

**Step 6: 运行测试确认通过**

Run: `cd backend && pytest tests/test_keywords.py -v`
Expected: PASS

**Step 7: Commit**

```bash
git add .
git commit -m "feat: add keywords CRUD API"
```

---

## Task 4: 关键词匹配服务

**Files:**
- Create: `backend/app/services/keyword_matcher.py`
- Create: `backend/tests/test_keyword_matcher.py`

**Step 1: 写匹配服务测试**

```python
# backend/tests/test_keyword_matcher.py
import pytest
from app.services.keyword_matcher import KeywordMatcher

def test_exact_match():
    matcher = KeywordMatcher()
    keywords = [
        {"keyword": "价格", "match_type": "exact", "reply_content": "100元", "priority": 10}
    ]
    result = matcher.match("价格", keywords)
    assert result == "100元"

def test_contains_match():
    matcher = KeywordMatcher()
    keywords = [
        {"keyword": "发货", "match_type": "contains", "reply_content": "3天内发货", "priority": 10}
    ]
    result = matcher.match("请问什么时候发货", keywords)
    assert result == "3天内发货"

def test_priority_order():
    matcher = KeywordMatcher()
    keywords = [
        {"keyword": "价格", "match_type": "contains", "reply_content": "低优先级", "priority": 1},
        {"keyword": "价格", "match_type": "contains", "reply_content": "高优先级", "priority": 10}
    ]
    result = matcher.match("产品价格多少", keywords)
    assert result == "高优先级"

def test_no_match():
    matcher = KeywordMatcher()
    keywords = [
        {"keyword": "价格", "match_type": "exact", "reply_content": "100元", "priority": 10}
    ]
    result = matcher.match("你好", keywords)
    assert result is None
```

**Step 2: 运行测试确认失败**

Run: `cd backend && pytest tests/test_keyword_matcher.py -v`
Expected: FAIL (module not found)

**Step 3: 实现关键词匹配服务**

```python
# backend/app/services/keyword_matcher.py
import re
from typing import List, Dict, Optional

class KeywordMatcher:
    def match(self, message: str, keywords: List[Dict]) -> Optional[str]:
        # 按优先级排序（降序）
        sorted_keywords = sorted(keywords, key=lambda x: x["priority"], reverse=True)

        for kw in sorted_keywords:
            keyword = kw["keyword"]
            match_type = kw["match_type"]

            matched = False
            if match_type == "exact":
                matched = message == keyword
            elif match_type == "contains":
                matched = keyword in message
            elif match_type == "regex":
                try:
                    matched = bool(re.search(keyword, message))
                except re.error:
                    continue

            if matched:
                return kw["reply_content"]

        return None
```

**Step 4: 运行测试确认通过**

Run: `cd backend && pytest tests/test_keyword_matcher.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add .
git commit -m "feat: add keyword matching service with priority support"
```

---

## Task 5: Instagram Webhook 处理

**Files:**
- Create: `backend/app/api/webhook.py`
- Create: `backend/app/services/instagram.py`
- Create: `backend/tests/test_webhook.py`

**Step 1: 写 Webhook 验证测试**

```python
# backend/tests/test_webhook.py
import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_webhook_verification():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/webhook/instagram", params={
            "hub.mode": "subscribe",
            "hub.verify_token": "test_token",
            "hub.challenge": "challenge_code"
        })
        assert response.status_code == 200
        assert response.text == "challenge_code"
```

**Step 2: 运行测试确认失败**

Run: `cd backend && pytest tests/test_webhook.py -v`
Expected: FAIL

**Step 3: 创建 Instagram 服务**

```python
# backend/app/services/instagram.py
import hashlib
import hmac
import httpx
from typing import Optional

from app.core.config import settings

class InstagramService:
    BASE_URL = "https://graph.facebook.com/v18.0"

    def verify_signature(self, payload: bytes, signature: str) -> bool:
        expected = hmac.new(
            settings.META_APP_SECRET.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(f"sha256={expected}", signature)

    async def send_message(self, recipient_id: str, message: str) -> bool:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/me/messages",
                params={"access_token": settings.INSTAGRAM_ACCESS_TOKEN},
                json={
                    "recipient": {"id": recipient_id},
                    "message": {"text": message}
                }
            )
            return response.status_code == 200

    def parse_webhook_message(self, data: dict) -> Optional[dict]:
        try:
            entry = data["entry"][0]
            messaging = entry["messaging"][0]

            if "message" not in messaging:
                return None

            return {
                "sender_id": messaging["sender"]["id"],
                "message_text": messaging["message"].get("text", ""),
                "message_id": messaging["message"]["mid"]
            }
        except (KeyError, IndexError):
            return None
```

**Step 4: 创建 Webhook API**

```python
# backend/app/api/webhook.py
from fastapi import APIRouter, Request, HTTPException, Depends, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.core.database import get_db
from app.models.keyword import Keyword
from app.models.message import Message, Direction, ReplySource
from app.services.instagram import InstagramService
from app.services.keyword_matcher import KeywordMatcher

router = APIRouter(prefix="/api/webhook", tags=["webhook"])
instagram_service = InstagramService()
keyword_matcher = KeywordMatcher()

@router.get("/instagram")
async def verify_webhook(
    hub_mode: str = None,
    hub_verify_token: str = None,
    hub_challenge: str = None
):
    if hub_mode == "subscribe" and hub_verify_token == settings.META_VERIFY_TOKEN:
        return int(hub_challenge) if hub_challenge else ""
    raise HTTPException(status_code=403, detail="Verification failed")

@router.post("/instagram")
async def handle_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    # 验证签名
    signature = request.headers.get("X-Hub-Signature-256", "")
    body = await request.body()

    if not instagram_service.verify_signature(body, signature):
        raise HTTPException(status_code=403, detail="Invalid signature")

    data = await request.json()
    parsed = instagram_service.parse_webhook_message(data)

    if not parsed:
        return {"status": "ok"}

    # 异步处理消息
    background_tasks.add_task(
        process_message,
        parsed["sender_id"],
        parsed["message_text"],
        db
    )

    return {"status": "ok"}

async def process_message(sender_id: str, message_text: str, db: AsyncSession):
    # 保存收到的消息
    incoming = Message(
        ig_user_id=sender_id,
        direction=Direction.IN,
        content=message_text
    )
    db.add(incoming)

    # 查询关键词
    result = await db.execute(
        select(Keyword).where(Keyword.is_active == True)
    )
    keywords = [
        {
            "keyword": k.keyword,
            "match_type": k.match_type.value,
            "reply_content": k.reply_content,
            "priority": k.priority,
            "id": k.id
        }
        for k in result.scalars().all()
    ]

    # 匹配关键词
    reply = keyword_matcher.match(message_text, keywords)
    reply_source = ReplySource.KEYWORD
    keyword_id = None

    if reply:
        # 找到匹配的关键词 ID
        for kw in keywords:
            if kw["reply_content"] == reply:
                keyword_id = kw["id"]
                break
    else:
        # 调用 GPT（Task 6 实现）
        from app.services.gpt import get_gpt_reply
        reply = await get_gpt_reply(message_text)
        reply_source = ReplySource.GPT

    if reply:
        # 发送回复
        await instagram_service.send_message(sender_id, reply)

        # 保存发送的消息
        outgoing = Message(
            ig_user_id=sender_id,
            direction=Direction.OUT,
            content=reply,
            reply_source=reply_source,
            keyword_id=keyword_id
        )
        db.add(outgoing)

    await db.commit()
```

**Step 5: 注册路由**

```python
# backend/app/main.py 添加
from app.api.webhook import router as webhook_router

app.include_router(webhook_router)
```

**Step 6: 运行测试确认通过**

Run: `cd backend && pytest tests/test_webhook.py -v`
Expected: PASS

**Step 7: Commit**

```bash
git add .
git commit -m "feat: add Instagram webhook handler with signature verification"
```

---

## Task 6: OpenAI GPT 兜底服务

**Files:**
- Create: `backend/app/services/gpt.py`
- Create: `backend/tests/test_gpt.py`

**Step 1: 写 GPT 服务测试**

```python
# backend/tests/test_gpt.py
import pytest
from unittest.mock import patch, AsyncMock
from app.services.gpt import get_gpt_reply

@pytest.mark.asyncio
async def test_gpt_reply():
    mock_response = AsyncMock()
    mock_response.choices = [AsyncMock()]
    mock_response.choices[0].message.content = "这是 GPT 的回复"

    with patch("app.services.gpt.client.chat.completions.create", return_value=mock_response):
        result = await get_gpt_reply("你好")
        assert result == "这是 GPT 的回复"
```

**Step 2: 运行测试确认失败**

Run: `cd backend && pytest tests/test_gpt.py -v`
Expected: FAIL

**Step 3: 实现 GPT 服务**

```python
# backend/app/services/gpt.py
from openai import AsyncOpenAI
from app.core.config import settings

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

SYSTEM_PROMPT = """你是一个专业的客服助手，代表公司回复 Instagram 私信。
请用友好、专业的语气回复客户问题。
回复要简洁，不超过 100 字。
如果不确定答案，引导客户联系人工客服。"""

async def get_gpt_reply(message: str) -> str:
    try:
        response = await client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": message}
            ],
            max_tokens=150,
            temperature=0.7
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return "抱歉，系统繁忙，请稍后再试或联系人工客服。"
```

**Step 4: 运行测试确认通过**

Run: `cd backend && pytest tests/test_gpt.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add .
git commit -m "feat: add OpenAI GPT fallback service"
```

---

## Task 7: 消息记录 API

**Files:**
- Create: `backend/app/schemas/message.py`
- Create: `backend/app/api/messages.py`
- Create: `backend/tests/test_messages.py`

**Step 1: 写消息 API 测试**

```python
# backend/tests/test_messages.py
import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_list_messages():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/messages/")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

@pytest.mark.asyncio
async def test_list_conversations():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/messages/conversations")
        assert response.status_code == 200
```

**Step 2: 运行测试确认失败**

Run: `cd backend && pytest tests/test_messages.py -v`
Expected: FAIL

**Step 3: 创建 Message Schema**

```python
# backend/app/schemas/message.py
from pydantic import BaseModel
from typing import Optional, List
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
```

**Step 4: 创建 Messages API**

```python
# backend/app/api/messages.py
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
```

**Step 5: 注册路由**

```python
# backend/app/main.py 添加
from app.api.messages import router as messages_router

app.include_router(messages_router)
```

**Step 6: 运行测试确认通过**

Run: `cd backend && pytest tests/test_messages.py -v`
Expected: PASS

**Step 7: Commit**

```bash
git add .
git commit -m "feat: add messages API with conversation grouping"
```

---

## Task 8: 系统设置 API

**Files:**
- Create: `backend/app/schemas/setting.py`
- Create: `backend/app/api/settings.py`
- Create: `backend/tests/test_settings.py`

**Step 1: 写设置 API 测试**

```python
# backend/tests/test_settings.py
import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_get_settings():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/settings/")
        assert response.status_code == 200

@pytest.mark.asyncio
async def test_update_setting():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.put("/api/settings/", json={
            "default_reply": "感谢您的消息，我们会尽快回复"
        })
        assert response.status_code == 200
```

**Step 2: 运行测试确认失败**

Run: `cd backend && pytest tests/test_settings.py -v`
Expected: FAIL

**Step 3: 创建 Setting Schema**

```python
# backend/app/schemas/setting.py
from pydantic import BaseModel
from typing import Dict, Any
from datetime import datetime

class SettingUpdate(BaseModel):
    settings: Dict[str, Any]

class SettingResponse(BaseModel):
    key: str
    value: str
    updated_at: datetime

    class Config:
        from_attributes = True
```

**Step 4: 创建 Settings API**

```python
# backend/app/api/settings.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Dict, Any

from app.core.database import get_db
from app.models.setting import Setting

router = APIRouter(prefix="/api/settings", tags=["settings"])

@router.get("/")
async def get_settings(db: AsyncSession = Depends(get_db)) -> Dict[str, str]:
    result = await db.execute(select(Setting))
    settings = result.scalars().all()
    return {s.key: s.value for s in settings}

@router.put("/")
async def update_settings(
    data: Dict[str, Any],
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    for key, value in data.items():
        result = await db.execute(select(Setting).where(Setting.key == key))
        setting = result.scalar_one_or_none()

        if setting:
            setting.value = str(value)
        else:
            setting = Setting(key=key, value=str(value))
            db.add(setting)

    await db.commit()

    # 返回更新后的设置
    result = await db.execute(select(Setting))
    settings = result.scalars().all()
    return {s.key: s.value for s in settings}
```

**Step 5: 注册路由**

```python
# backend/app/main.py 添加
from app.api.settings import router as settings_router

app.include_router(settings_router)
```

**Step 6: 运行测试确认通过**

Run: `cd backend && pytest tests/test_settings.py -v`
Expected: PASS

**Step 7: Commit**

```bash
git add .
git commit -m "feat: add settings API"
```

---

## Task 9: JWT 认证

**Files:**
- Create: `backend/app/core/auth.py`
- Create: `backend/app/api/auth.py`
- Modify: `backend/app/api/keywords.py` (添加认证)

**Step 1: 创建认证服务**

```python
# backend/app/core/auth.py
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(hours=24))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm="HS256")

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.JWT_SECRET_KEY,
            algorithms=["HS256"]
        )
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
```

**Step 2: 创建登录 API**

```python
# backend/app/api/auth.py
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.auth import create_access_token, pwd_context
from app.models.setting import Setting

router = APIRouter(prefix="/api/auth", tags=["auth"])

class LoginRequest(BaseModel):
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    # 从设置表获取密码哈希
    result = await db.execute(select(Setting).where(Setting.key == "admin_password_hash"))
    setting = result.scalar_one_or_none()

    if not setting or not pwd_context.verify(data.password, setting.value):
        raise HTTPException(status_code=401, detail="Invalid password")

    token = create_access_token({"sub": "admin"})
    return TokenResponse(access_token=token)
```

**Step 3: 为 API 添加认证保护**

```python
# backend/app/api/keywords.py 修改
from app.core.auth import verify_token

@router.post("/", response_model=KeywordResponse, status_code=status.HTTP_201_CREATED)
async def create_keyword(
    data: KeywordCreate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(verify_token)  # 添加认证
):
    # ... 原有代码
```

对 PUT 和 DELETE 也添加同样的认证依赖。

**Step 4: 注册路由**

```python
# backend/app/main.py 添加
from app.api.auth import router as auth_router

app.include_router(auth_router)
```

**Step 5: Commit**

```bash
git add .
git commit -m "feat: add JWT authentication for admin APIs"
```

---

## Task 10: React 前端 - 基础布局

**Files:**
- Modify: `frontend/src/App.tsx`
- Create: `frontend/src/layouts/AdminLayout.tsx`
- Create: `frontend/src/pages/Login.tsx`
- Create: `frontend/src/services/api.ts`

**Step 1: 创建 API 服务**

```typescript
// frontend/src/services/api.ts
import axios from 'axios';

const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000/api',
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export default api;
```

**Step 2: 创建登录页**

```typescript
// frontend/src/pages/Login.tsx
import React, { useState } from 'react';
import { Form, Input, Button, Card, message } from 'antd';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';

const Login: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const onFinish = async (values: { password: string }) => {
    setLoading(true);
    try {
      const { data } = await api.post('/auth/login', values);
      localStorage.setItem('token', data.access_token);
      message.success('登录成功');
      navigate('/admin/keywords');
    } catch (error) {
      message.error('密码错误');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}>
      <Card title="Instagram 自动回复管理后台" style={{ width: 400 }}>
        <Form onFinish={onFinish}>
          <Form.Item name="password" rules={[{ required: true, message: '请输入密码' }]}>
            <Input.Password placeholder="管理员密码" />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" loading={loading} block>
              登录
            </Button>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
};

export default Login;
```

**Step 3: 创建管理布局**

```typescript
// frontend/src/layouts/AdminLayout.tsx
import React from 'react';
import { Layout, Menu } from 'antd';
import { MessageOutlined, TagsOutlined, SettingOutlined } from '@ant-design/icons';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';

const { Header, Sider, Content } = Layout;

const AdminLayout: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();

  const menuItems = [
    { key: '/admin/keywords', icon: <TagsOutlined />, label: '关键词管理' },
    { key: '/admin/messages', icon: <MessageOutlined />, label: '消息记录' },
    { key: '/admin/settings', icon: <SettingOutlined />, label: '系统设置' },
  ];

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider>
        <div style={{ height: 32, margin: 16, color: 'white', textAlign: 'center' }}>
          IG Bot
        </div>
        <Menu
          theme="dark"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
        />
      </Sider>
      <Layout>
        <Header style={{ background: '#fff', padding: 0 }} />
        <Content style={{ margin: 16 }}>
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
};

export default AdminLayout;
```

**Step 4: 配置路由**

```typescript
// frontend/src/App.tsx
import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Login from './pages/Login';
import AdminLayout from './layouts/AdminLayout';
import Keywords from './pages/Keywords';
import Messages from './pages/Messages';
import Settings from './pages/Settings';

const App: React.FC = () => {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/admin" element={<AdminLayout />}>
          <Route path="keywords" element={<Keywords />} />
          <Route path="messages" element={<Messages />} />
          <Route path="settings" element={<Settings />} />
        </Route>
        <Route path="*" element={<Navigate to="/login" />} />
      </Routes>
    </BrowserRouter>
  );
};

export default App;
```

**Step 5: Commit**

```bash
git add .
git commit -m "feat: add React frontend with login and admin layout"
```

---

## Task 11: React 前端 - 关键词管理页

**Files:**
- Create: `frontend/src/pages/Keywords.tsx`

**Step 1: 创建关键词管理页面**

```typescript
// frontend/src/pages/Keywords.tsx
import React, { useState, useEffect } from 'react';
import { Table, Button, Modal, Form, Input, Select, Switch, message, Space, Popconfirm } from 'antd';
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons';
import api from '../services/api';

interface Keyword {
  id: string;
  keyword: string;
  match_type: string;
  reply_content: string;
  priority: number;
  is_active: boolean;
}

const Keywords: React.FC = () => {
  const [keywords, setKeywords] = useState<Keyword[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingKeyword, setEditingKeyword] = useState<Keyword | null>(null);
  const [form] = Form.useForm();

  const fetchKeywords = async () => {
    setLoading(true);
    try {
      const { data } = await api.get('/keywords/');
      setKeywords(data);
    } catch (error) {
      message.error('获取关键词失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchKeywords();
  }, []);

  const handleSubmit = async (values: any) => {
    try {
      if (editingKeyword) {
        await api.put(`/keywords/${editingKeyword.id}`, values);
        message.success('更新成功');
      } else {
        await api.post('/keywords/', values);
        message.success('创建成功');
      }
      setModalVisible(false);
      form.resetFields();
      setEditingKeyword(null);
      fetchKeywords();
    } catch (error) {
      message.error('操作失败');
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await api.delete(`/keywords/${id}`);
      message.success('删除成功');
      fetchKeywords();
    } catch (error) {
      message.error('删除失败');
    }
  };

  const columns = [
    { title: '关键词', dataIndex: 'keyword', key: 'keyword' },
    {
      title: '匹配方式',
      dataIndex: 'match_type',
      key: 'match_type',
      render: (type: string) => ({ exact: '精确', contains: '包含', regex: '正则' }[type])
    },
    { title: '回复内容', dataIndex: 'reply_content', key: 'reply_content', ellipsis: true },
    { title: '优先级', dataIndex: 'priority', key: 'priority' },
    {
      title: '状态',
      dataIndex: 'is_active',
      key: 'is_active',
      render: (active: boolean) => <Switch checked={active} disabled />
    },
    {
      title: '操作',
      key: 'action',
      render: (_: any, record: Keyword) => (
        <Space>
          <Button icon={<EditOutlined />} onClick={() => {
            setEditingKeyword(record);
            form.setFieldsValue(record);
            setModalVisible(true);
          }} />
          <Popconfirm title="确认删除?" onConfirm={() => handleDelete(record.id)}>
            <Button icon={<DeleteOutlined />} danger />
          </Popconfirm>
        </Space>
      )
    }
  ];

  return (
    <div>
      <div style={{ marginBottom: 16 }}>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => {
          setEditingKeyword(null);
          form.resetFields();
          setModalVisible(true);
        }}>
          添加关键词
        </Button>
      </div>

      <Table columns={columns} dataSource={keywords} rowKey="id" loading={loading} />

      <Modal
        title={editingKeyword ? '编辑关键词' : '添加关键词'}
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        onOk={() => form.submit()}
      >
        <Form form={form} layout="vertical" onFinish={handleSubmit}>
          <Form.Item name="keyword" label="关键词" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="match_type" label="匹配方式" initialValue="contains">
            <Select options={[
              { value: 'exact', label: '精确匹配' },
              { value: 'contains', label: '包含匹配' },
              { value: 'regex', label: '正则匹配' },
            ]} />
          </Form.Item>
          <Form.Item name="reply_content" label="回复内容" rules={[{ required: true }]}>
            <Input.TextArea rows={4} />
          </Form.Item>
          <Form.Item name="priority" label="优先级" initialValue={0}>
            <Input type="number" />
          </Form.Item>
          <Form.Item name="is_active" label="启用" valuePropName="checked" initialValue={true}>
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default Keywords;
```

**Step 2: Commit**

```bash
git add .
git commit -m "feat: add keywords management page"
```

---

## Task 12: React 前端 - 消息记录页

**Files:**
- Create: `frontend/src/pages/Messages.tsx`

**Step 1: 创建消息记录页面**

```typescript
// frontend/src/pages/Messages.tsx
import React, { useState, useEffect } from 'react';
import { List, Card, Tag, Typography, Empty } from 'antd';
import api from '../services/api';

const { Text } = Typography;

interface Message {
  id: string;
  ig_user_id: string;
  ig_username: string;
  direction: 'in' | 'out';
  content: string;
  reply_source: string;
  created_at: string;
}

interface Conversation {
  ig_user_id: string;
  ig_username: string;
  last_message: string;
  last_message_time: string;
  message_count: number;
}

const Messages: React.FC = () => {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [selectedUser, setSelectedUser] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchConversations();
  }, []);

  const fetchConversations = async () => {
    setLoading(true);
    try {
      const { data } = await api.get('/messages/conversations');
      setConversations(data);
    } catch (error) {
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const fetchMessages = async (userId: string) => {
    setSelectedUser(userId);
    try {
      const { data } = await api.get('/messages/', { params: { ig_user_id: userId } });
      setMessages(data);
    } catch (error) {
      console.error(error);
    }
  };

  const sourceColors: Record<string, string> = {
    keyword: 'green',
    gpt: 'blue',
    manual: 'orange'
  };

  return (
    <div style={{ display: 'flex', gap: 16 }}>
      <Card title="对话列表" style={{ width: 300 }} loading={loading}>
        {conversations.length === 0 ? (
          <Empty description="暂无对话" />
        ) : (
          <List
            dataSource={conversations}
            renderItem={(conv) => (
              <List.Item
                onClick={() => fetchMessages(conv.ig_user_id)}
                style={{
                  cursor: 'pointer',
                  background: selectedUser === conv.ig_user_id ? '#f0f0f0' : undefined,
                  padding: 8
                }}
              >
                <List.Item.Meta
                  title={conv.ig_username || conv.ig_user_id}
                  description={
                    <Text ellipsis style={{ width: 200 }}>{conv.last_message}</Text>
                  }
                />
              </List.Item>
            )}
          />
        )}
      </Card>

      <Card title="消息详情" style={{ flex: 1 }}>
        {!selectedUser ? (
          <Empty description="请选择一个对话" />
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {messages.map((msg) => (
              <div
                key={msg.id}
                style={{
                  alignSelf: msg.direction === 'out' ? 'flex-end' : 'flex-start',
                  maxWidth: '70%'
                }}
              >
                <Card
                  size="small"
                  style={{
                    background: msg.direction === 'out' ? '#1890ff' : '#f0f0f0',
                    color: msg.direction === 'out' ? 'white' : 'inherit'
                  }}
                >
                  <p style={{ margin: 0 }}>{msg.content}</p>
                  {msg.direction === 'out' && msg.reply_source && (
                    <Tag color={sourceColors[msg.reply_source]} style={{ marginTop: 4 }}>
                      {msg.reply_source}
                    </Tag>
                  )}
                </Card>
                <Text type="secondary" style={{ fontSize: 12 }}>
                  {new Date(msg.created_at).toLocaleString()}
                </Text>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
};

export default Messages;
```

**Step 2: Commit**

```bash
git add .
git commit -m "feat: add messages page with conversation view"
```

---

## Task 13: React 前端 - 系统设置页

**Files:**
- Create: `frontend/src/pages/Settings.tsx`

**Step 1: 创建设置页面**

```typescript
// frontend/src/pages/Settings.tsx
import React, { useState, useEffect } from 'react';
import { Card, Form, Input, Button, message, Divider } from 'antd';
import api from '../services/api';

const Settings: React.FC = () => {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchSettings();
  }, []);

  const fetchSettings = async () => {
    try {
      const { data } = await api.get('/settings/');
      form.setFieldsValue(data);
    } catch (error) {
      console.error(error);
    }
  };

  const handleSubmit = async (values: any) => {
    setLoading(true);
    try {
      await api.put('/settings/', values);
      message.success('保存成功');
    } catch (error) {
      message.error('保存失败');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card title="系统设置">
      <Form form={form} layout="vertical" onFinish={handleSubmit} style={{ maxWidth: 600 }}>
        <Divider>API 配置</Divider>

        <Form.Item name="openai_api_key" label="OpenAI API Key">
          <Input.Password placeholder="sk-..." />
        </Form.Item>

        <Divider>默认回复</Divider>

        <Form.Item name="default_reply" label="默认兜底回复">
          <Input.TextArea
            rows={3}
            placeholder="当关键词和 GPT 都无法回复时的默认消息"
          />
        </Form.Item>

        <Form.Item name="gpt_system_prompt" label="GPT 系统提示词">
          <Input.TextArea
            rows={5}
            placeholder="自定义 GPT 的角色和回复风格"
          />
        </Form.Item>

        <Divider>安全设置</Divider>

        <Form.Item name="new_password" label="修改管理密码">
          <Input.Password placeholder="留空则不修改" />
        </Form.Item>

        <Form.Item>
          <Button type="primary" htmlType="submit" loading={loading}>
            保存设置
          </Button>
        </Form.Item>
      </Form>
    </Card>
  );
};

export default Settings;
```

**Step 2: Commit**

```bash
git add .
git commit -m "feat: add settings page"
```

---

## Task 14: Celery 异步任务配置

**Files:**
- Create: `backend/app/worker.py`
- Create: `backend/app/tasks/reply.py`
- Modify: `backend/app/api/webhook.py`

**Step 1: 创建 Celery Worker**

```python
# backend/app/worker.py
from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "ig_bot",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)
```

**Step 2: 创建回复任务**

```python
# backend/app/tasks/reply.py
from app.worker import celery_app
from app.services.instagram import InstagramService
from app.services.keyword_matcher import KeywordMatcher
from app.services.gpt import get_gpt_reply

instagram_service = InstagramService()
keyword_matcher = KeywordMatcher()

@celery_app.task
def process_reply_task(sender_id: str, message_text: str, keywords: list):
    import asyncio
    asyncio.run(_process_reply(sender_id, message_text, keywords))

async def _process_reply(sender_id: str, message_text: str, keywords: list):
    # 匹配关键词
    reply = keyword_matcher.match(message_text, keywords)

    if not reply:
        # 调用 GPT
        reply = await get_gpt_reply(message_text)

    if reply:
        await instagram_service.send_message(sender_id, reply)
```

**Step 3: 修改 Webhook 使用 Celery**

```python
# backend/app/api/webhook.py 修改 handle_webhook
from app.tasks.reply import process_reply_task

@router.post("/instagram")
async def handle_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    # ... 验证签名代码 ...

    # 获取关键词列表
    result = await db.execute(select(Keyword).where(Keyword.is_active == True))
    keywords = [...]  # 转换为 dict 列表

    # 发送到 Celery 队列
    process_reply_task.delay(parsed["sender_id"], parsed["message_text"], keywords)

    return {"status": "ok"}
```

**Step 4: Commit**

```bash
git add .
git commit -m "feat: add Celery async task processing for replies"
```

---

## Task 15: Docker 部署配置

**Files:**
- Create: `docker-compose.yml`
- Create: `backend/Dockerfile`
- Create: `frontend/Dockerfile`
- Create: `nginx.conf`

**Step 1: 创建 docker-compose.yml**

```yaml
# docker-compose.yml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/ig_bot
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - db
      - redis

  celery:
    build: ./backend
    command: celery -A app.worker worker --loglevel=info
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/ig_bot
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - db
      - redis

  frontend:
    build: ./frontend
    ports:
      - "3000:80"

  db:
    image: postgres:15
    environment:
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
      - POSTGRES_DB=ig_bot
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data

volumes:
  postgres_data:
  redis_data:
```

**Step 2: 创建 Backend Dockerfile**

```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Step 3: 创建 Frontend Dockerfile**

```dockerfile
# frontend/Dockerfile
FROM node:18-alpine as build

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/build /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
```

**Step 4: 创建 nginx.conf**

```nginx
# nginx.conf
server {
    listen 80;

    location / {
        root /usr/share/nginx/html;
        index index.html;
        try_files $uri $uri/ /index.html;
    }

    location /api {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

**Step 5: 验证 Docker 构建**

Run: `docker-compose build`
Expected: All images build successfully

**Step 6: Commit**

```bash
git add .
git commit -m "chore: add Docker deployment configuration"
```

---

## 完成检查清单

- [ ] Task 1: 项目初始化
- [ ] Task 2: 数据库配置和模型
- [ ] Task 3: 关键词 CRUD API
- [ ] Task 4: 关键词匹配服务
- [ ] Task 5: Instagram Webhook 处理
- [ ] Task 6: OpenAI GPT 兜底服务
- [ ] Task 7: 消息记录 API
- [ ] Task 8: 系统设置 API
- [ ] Task 9: JWT 认证
- [ ] Task 10: React 前端 - 基础布局
- [ ] Task 11: React 前端 - 关键词管理页
- [ ] Task 12: React 前端 - 消息记录页
- [ ] Task 13: React 前端 - 系统设置页
- [ ] Task 14: Celery 异步任务配置
- [ ] Task 15: Docker 部署配置

---

## Meta App 配置指南

在开始开发之前，需要先在 Meta Developer 完成以下配置：

1. 访问 https://developers.facebook.com/
2. 创建一个新 App，选择 "Business" 类型
3. 添加 "Instagram" 产品
4. 配置 Instagram Messaging API：
   - 添加 Webhook URL: `https://your-domain.com/api/webhook/instagram`
   - 设置 Verify Token（与 .env 中的 META_VERIFY_TOKEN 一致）
   - 订阅 `messages` 字段
5. 获取 Page Access Token 并配置到 .env