"""services/auth_service.py · 微信登录（code2session）与 JWT 签发 / 校验。"""

import time

import httpx
import jwt

from app.config import get_settings
from app.domain.errors import LOGIN_FAILED, UNAUTHORIZED, AppError

WX_CODE2SESSION_URL = "https://api.weixin.qq.com/sns/jscode2session"


def create_token(openid: str) -> tuple[str, int]:
    s = get_settings()
    now = int(time.time())
    expires_in = s.JWT_EXPIRES_HOURS * 3600
    payload = {"sub": openid, "iat": now, "exp": now + expires_in}
    token = jwt.encode(payload, s.JWT_SECRET, algorithm="HS256")
    return token, expires_in


def decode_token(token: str) -> str:
    s = get_settings()
    try:
        payload = jwt.decode(token, s.JWT_SECRET, algorithms=["HS256"], leeway=30)
    except jwt.PyJWTError as exc:
        raise AppError(UNAUTHORIZED, "登录已失效，请重试", http_status=401) from exc
    sub = payload.get("sub")
    if not isinstance(sub, str) or not sub:
        raise AppError(UNAUTHORIZED, "登录已失效，请重试", http_status=401)
    return sub


async def login_with_code(code: str) -> str:
    """code 换 openid。dev 且配置了 DEV_FAKE_OPENID 时跳过微信调用（prod 强制忽略）。"""
    s = get_settings()
    if s.ENV == "dev" and s.DEV_FAKE_OPENID:
        return s.DEV_FAKE_OPENID
    if not s.WX_APPID or not s.WX_APPSECRET:
        raise AppError(LOGIN_FAILED, "登录服务未配置，请稍后重试", retryable=True, http_status=401)
    params = {
        "appid": s.WX_APPID,
        "secret": s.WX_APPSECRET,
        "js_code": code,
        "grant_type": "authorization_code",
    }
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(WX_CODE2SESSION_URL, params=params)
            data = resp.json()
    except Exception as exc:  # noqa: BLE001
        raise AppError(LOGIN_FAILED, "登录开小差了，请稍后重试", retryable=True, http_status=401) from exc
    openid = data.get("openid")
    if not isinstance(openid, str) or not openid:
        raise AppError(LOGIN_FAILED, "登录没成功，请重试", retryable=True, http_status=401)
    return openid
