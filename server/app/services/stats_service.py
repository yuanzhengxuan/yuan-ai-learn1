"""services/stats_service.py · 学习统计（概览；S4 扩展趋势与薄弱点）。"""

from app.domain.stats import overview


async def get_overview(store, openid: str) -> dict:
    totals = await store.get_totals(openid)
    return overview(totals)
