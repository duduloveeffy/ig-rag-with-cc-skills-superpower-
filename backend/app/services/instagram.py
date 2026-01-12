import hashlib
import hmac
import httpx
from typing import Optional

from app.core.config import settings


class InstagramService:
    BASE_URL = "https://graph.facebook.com/v18.0"

    def verify_signature(self, payload: bytes, signature: str) -> bool:
        """验证 Meta Webhook 请求签名"""
        expected = hmac.new(
            settings.META_APP_SECRET.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(f"sha256={expected}", signature)

    async def send_message(self, recipient_id: str, message: str) -> bool:
        """通过 Graph API 发送消息"""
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
        """解析 Webhook 推送的消息"""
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