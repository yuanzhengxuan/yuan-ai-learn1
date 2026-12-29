"""domain/quota.py · 每日 3 组额度纯函数（北京时间自然日）。"""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

BEIJING = ZoneInfo("Asia/Shanghai")


def beijing_day_bounds(now_utc: datetime) -> tuple[datetime, datetime]:
    """返回当前北京时间自然日对应的 UTC 区间 [start, end)。"""
    if now_utc.tzinfo is None:
        now_utc = now_utc.replace(tzinfo=UTC)
    local = now_utc.astimezone(BEIJING)
    start_local = local.replace(hour=0, minute=0, second=0, microsecond=0)
    end_local = start_local + timedelta(days=1)
    return start_local.astimezone(UTC), end_local.astimezone(UTC)


def compute_quota(raw_used: int, limit: int, now_utc: datetime) -> dict:
    used = max(0, min(int(raw_used), limit))
    remaining = max(0, limit - used)
    _, day_end = beijing_day_bounds(now_utc)
    reset_at = day_end.astimezone(UTC).isoformat().replace("+00:00", "Z")
    return {"limit": limit, "used": used, "remaining": remaining, "resetAt": reset_at}
