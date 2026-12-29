"""services/quota_service.py · 每日 3 组额度查询（预占在 MySqlStore.reserve_generation）。"""

from datetime import UTC, datetime, timedelta

from app.config import get_settings
from app.domain.quota import beijing_day_bounds, compute_quota


async def get_quota(store, openid: str, now: datetime | None = None) -> dict:
    now = now or datetime.now(UTC)
    s = get_settings()
    day_start, day_end = beijing_day_bounds(now)
    stale_before = now - timedelta(seconds=s.GENERATING_STALE_SECONDS)
    raw_used = await store.count_quota_used(openid, day_start, day_end, stale_before)
    return compute_quota(raw_used, s.DAILY_GROUP_LIMIT, now)
