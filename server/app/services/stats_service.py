"""services/stats_service.py · 学习统计（概览 / 趋势 / 薄弱点 TOP5）。"""

from app.domain.stats import overview


async def get_overview(store, openid: str) -> dict:
    totals = await store.get_totals(openid)
    return overview(totals)


async def get_stats(store, openid: str) -> dict:
    return {
        "stats": await get_overview(store, openid),
        "trend": await store.get_trend(openid, 8),
        "weakPoints": await store.get_weak_points(openid, 5),
    }
