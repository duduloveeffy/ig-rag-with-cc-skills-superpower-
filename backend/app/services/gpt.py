# backend/app/services/gpt.py
from openai import AsyncOpenAI
from app.core.config import settings

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

SYSTEM_PROMPT = """你是一个专业的客服助手，代表公司回复 Instagram 私信。
请用友好、专业的语气回复客户问题。
回复要简洁，不超过 100 字。
如果不确定答案，引导客户联系人工客服。"""

async def get_gpt_reply(message: str) -> str:
    """
    调用 OpenAI GPT 生成回复

    Args:
        message: 用户发送的消息

    Returns:
        GPT 生成的回复内容
    """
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
        # 发生错误时返回默认消息
        return "抱歉，系统繁忙，请稍后再试或联系人工客服。"