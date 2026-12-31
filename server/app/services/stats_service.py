"""services/stats_service.py · 学习统计（概览 / 趋势 / 薄弱点 TOP5）。"""

from app.domain.stats import overview


async def get_overview(store, openid: str) -> dict:
    totals = await store.get_totals(openid)
    return overview(totals)


async def get_stats(store, openid: str) -> dict:
    weak_points = await store.get_weak_points(openid, 5)
    practiced = await store.get_practiced_knowledge_points(openid)
    ordered_kps = list(
        dict.fromkeys(
            [item["knowledgePoint"] for item in weak_points] + sorted(practiced)
        )
    )
    knowledge_trends = await store.get_knowledge_trends(
        openid,
        ordered_kps,
        8,
    )
    return {
        "stats": await get_overview(store, openid),
        "trend": await store.get_trend(openid, 8),
        "weakPoints": weak_points,
        "knowledgeTrends": knowledge_trends,
    }
