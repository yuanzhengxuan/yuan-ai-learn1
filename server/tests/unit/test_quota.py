"""domain/quota 单元测试：北京时间日界、额度计算。"""

from datetime import UTC, datetime

from app.domain.quota import beijing_day_bounds, compute_quota


def test_beijing_day_bounds_cross_utc_midnight():
    # 2026-12-29 15:59:59 UTC = 北京时间 23:59:59 → 当日从 12-28 16:00 UTC 开始
    start, end = beijing_day_bounds(datetime(2026, 12, 29, 15, 59, 59, tzinfo=UTC))
    assert start == datetime(2026, 12, 28, 16, 0, 0, tzinfo=UTC)
    assert end == datetime(2026, 12, 29, 16, 0, 0, tzinfo=UTC)


def test_beijing_day_bounds_at_beijing_midnight():
    # 2026-12-29 16:00:00 UTC = 北京时间 12-30 00:00:00
    start, end = beijing_day_bounds(datetime(2026, 12, 29, 16, 0, 0, tzinfo=UTC))
    assert start == datetime(2026, 12, 29, 16, 0, 0, tzinfo=UTC)
    assert end == datetime(2026, 12, 30, 16, 0, 0, tzinfo=UTC)


def test_compute_quota_basic():
    now = datetime(2026, 12, 29, 8, 0, 0, tzinfo=UTC)
    q = compute_quota(0, 3, now)
    assert q == {"limit": 3, "used": 0, "remaining": 3, "resetAt": "2026-12-29T16:00:00Z"}

    q = compute_quota(2, 3, now)
    assert q["used"] == 2 and q["remaining"] == 1


def test_compute_quota_clamps_used_and_remaining():
    now = datetime(2026, 12, 29, 8, 0, 0, tzinfo=UTC)
    q = compute_quota(5, 3, now)
    assert q["used"] == 3
    assert q["remaining"] == 0
