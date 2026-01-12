import asyncio
from app.worker import celery_app
from app.services.instagram import InstagramService
from app.services.keyword_matcher import KeywordMatcher
from app.services.gpt import get_gpt_reply

instagram_service = InstagramService()
keyword_matcher = KeywordMatcher()

@celery_app.task(name="process_reply")
def process_reply_task(sender_id: str, message_text: str, keywords: list):
    """
    处理消息回复的异步任务

    Args:
        sender_id: 发送者 Instagram ID
        message_text: 消息内容
        keywords: 关键词规则列表
    """
    asyncio.run(_process_reply(sender_id, message_text, keywords))

async def _process_reply(sender_id: str, message_text: str, keywords: list):
    """异步处理回复逻辑"""
    # 匹配关键词
    reply = keyword_matcher.match(message_text, keywords)

    if not reply:
        # 调用 GPT 生成回复
        reply = await get_gpt_reply(message_text)

    if reply:
        # 发送回复
        await instagram_service.send_message(sender_id, reply)