"""services/user_service.py · 当前用户资料 + 概览 + 额度。"""

import uuid
from pathlib import Path

from fastapi import UploadFile

from app.config import get_settings
from app.domain.errors import INVALID_INPUT, AppError
from app.schemas.user import UpdateProfileRequest
from app.services.quota_service import get_quota
from app.services.stats_service import get_overview


async def get_me(store, openid: str) -> dict:
    user = await store.upsert_user(openid, touch_login=False)
    stats = await get_overview(store, openid)
    quota = await get_quota(store, openid)
    return {"user": user.model_dump(), "stats": stats, "quota": quota}


async def update_me(store, openid: str, payload: UpdateProfileRequest) -> dict:
    user = await store.update_user_profile(
        openid,
        nickname=payload.nickname,
        avatar_url=payload.avatarUrl,
    )
    return {"user": user.model_dump()}


def _detect_avatar_ext(data: bytes) -> str | None:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


async def save_avatar(upload: UploadFile) -> dict:
    s = get_settings()
    try:
        data = await upload.read(s.AVATAR_MAX_BYTES + 1)
    finally:
        await upload.close()
    if not data:
        raise AppError(INVALID_INPUT, "请选择一张头像图片", http_status=400)
    if len(data) > s.AVATAR_MAX_BYTES:
        limit_mb = s.AVATAR_MAX_BYTES / 1024 / 1024
        raise AppError(INVALID_INPUT, f"头像图片不能超过 {limit_mb:g}MB", http_status=400)
    ext = _detect_avatar_ext(data)
    if ext is None:
        raise AppError(INVALID_INPUT, "头像仅支持 PNG、JPEG、WebP、GIF 图片", http_status=400)
    directory = Path(s.AVATAR_DIR)
    directory.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.{ext}"
    (directory / filename).write_bytes(data)
    return {"avatarUrl": f"/uploads/avatars/{filename}"}
