"""api/deps.py · 依赖注入：SessionStore 与当前身份。"""

from fastapi import Header, Request

from app.domain.errors import UNAUTHORIZED, AppError
from app.services.auth_service import decode_token
from app.storage.base import SessionStore


def get_store(request: Request) -> SessionStore:
    return request.app.state.store


async def get_current_openid(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AppError(UNAUTHORIZED, "请先登录", http_status=401)
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise AppError(UNAUTHORIZED, "请先登录", http_status=401)
    return decode_token(token)
