"""domain/validate.py · 输入校验纯函数（不依赖 FastAPI / storage）。"""

from app.domain.errors import INVALID_INPUT, AppError

MAX_TOPIC_LEN = 500


def validate_topic(raw: str | None) -> str:
    """trim 后 1–500 字符，必须含有效文字（拒绝空 / 纯符号）。"""
    if raw is None:
        raise AppError(INVALID_INPUT, "先写点想学的内容吧，一句话也行")
    topic = raw.strip()
    if not topic:
        raise AppError(INVALID_INPUT, "先写点想学的内容吧，一句话也行")
    if len(topic) > MAX_TOPIC_LEN:
        raise AppError(INVALID_INPUT, f"主题太长了，{MAX_TOPIC_LEN} 字以内就好")
    if not any(ch.isalnum() for ch in topic):
        raise AppError(INVALID_INPUT, "别全是符号呀，写两个字呗")
    return topic
