"""services/user_service.py · 当前用户资料 + 概览 + 额度。"""

from app.services.quota_service import get_quota
from app.services.stats_service import get_overview


async def get_me(store, openid: str) -> dict:
    user = await store.upsert_user(openid, touch_login=False)
    stats = await get_overview(store, openid)
    quota = await get_quota(store, openid)
    return {"user": user.model_dump(), "stats": stats, "quota": quota}
