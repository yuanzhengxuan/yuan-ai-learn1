"""services/share_service.py · 分享快照（仅本人已报告会话可分享，幂等）。"""

import uuid
from datetime import UTC, datetime

from app.domain.errors import FORBIDDEN, INCOMPLETE, NOT_FOUND, AppError


async def create_share(store, openid: str, session_id: str) -> dict:
    session = await store.get(session_id)
    if session is None:
        raise AppError(NOT_FOUND, "会话不存在", http_status=404)
    if session.ownerOpenid != openid:
        raise AppError(FORBIDDEN, "无权访问该会话", http_status=403)
    if session.status != "reported" or session.report is None:
        raise AppError(INCOMPLETE, "先答完并生成报告再分享", http_status=409)
    existing = await store.get_share_by_session(session_id)
    if existing is not None:
        return {"shareId": existing["shareId"]}
    user = await store.upsert_user(openid, touch_login=False)
    snapshot = {
        "share_id": uuid.uuid4().hex,
        "session_id": session_id,
        "user_id": user.userId,
        "nickname": user.nickname,
        "topic": session.topic,
        "difficulty": session.difficulty,
        "total": session.actualCount,
        "correct_count": session.report.correctCount,
        "score_pct": session.report.scorePct,
        "duration_ms": session.report.durationMs,
        "summary": list(session.report.summary),
        "summary_source": session.report.summarySource,
        "finished_at": session.report.generatedAt,
        "created_at": datetime.now(UTC),
    }
    share_id = await store.create_share(snapshot)
    return {"shareId": share_id}


async def get_public_share(store, share_id: str) -> dict:
    data = await store.get_share(share_id)
    if data is None:
        raise AppError(NOT_FOUND, "分享不存在或已失效", http_status=404)
    return data
