# backend/app/services/keyword_matcher.py
import re
from typing import List, Dict, Optional

class KeywordMatcher:
    def match(self, message: str, keywords: List[Dict]) -> Optional[str]:
        """
        匹配消息与关键词规则

        Args:
            message: 用户发送的消息
            keywords: 关键词规则列表，每个元素包含 keyword, match_type, reply_content, priority

        Returns:
            匹配到的回复内容，如果没有匹配则返回 None
        """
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