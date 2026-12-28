"""ChatDeepSeek 配置（langchain-deepseek）。"""

from langchain_deepseek import ChatDeepSeek

from app.config import get_settings

# 初值，D2 用 10 次实测调优（方案 §4.5.1）
LLM_MAX_TOKENS_GENERATE = 3000
LLM_MAX_TOKENS_REPORT = 800


def create_chat_model(*, max_tokens: int, timeout_s: float | None = None) -> ChatDeepSeek:
    """构造 ChatDeepSeek（重试由业务层做，max_retries=0）。"""
    s = get_settings()
    return ChatDeepSeek(
        model=s.LLM_MODEL,
        api_key=s.DEEPSEEK_API_KEY,
        base_url=s.LLM_BASE_URL,
        temperature=0.3,
        max_tokens=max_tokens,
        timeout=timeout_s if timeout_s is not None else s.LLM_TIMEOUT_MS / 1000,
        max_retries=0,
    )
