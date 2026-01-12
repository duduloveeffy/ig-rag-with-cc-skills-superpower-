from fastapi import APIRouter, Request, HTTPException, Query

from app.core.config import settings
from app.services.instagram import InstagramService

router = APIRouter(prefix="/api/webhook", tags=["webhook"])
instagram_service = InstagramService()


@router.get("/instagram")
async def verify_webhook(
    mode: str = Query(None, alias="hub.mode"),
    verify_token: str = Query(None, alias="hub.verify_token"),
    challenge: str = Query(None, alias="hub.challenge")
):
    """Meta Webhook 验证端点"""
    if mode == "subscribe" and verify_token == settings.META_VERIFY_TOKEN:
        return int(challenge) if challenge else ""
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/instagram")
async def handle_webhook(request: Request):
    """接收 Meta Webhook 推送"""
    # 验证签名
    signature = request.headers.get("X-Hub-Signature-256", "")
    body = await request.body()

    if signature and not instagram_service.verify_signature(body, signature):
        raise HTTPException(status_code=403, detail="Invalid signature")

    data = await request.json()
    parsed = instagram_service.parse_webhook_message(data)

    if parsed:
        # TODO: 在 Task 6 中添加消息处理逻辑
        print(f"Received message from {parsed['sender_id']}: {parsed['message_text']}")

    # Meta 要求快速返回 200
    return {"status": "ok"}