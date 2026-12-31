"""services/history_service.py · 学习记录删除（软删除）。"""

from app.domain.errors import FORBIDDEN, NOT_FOUND, AppError


async def delete_history(store, openid: str, session_id: str) -> dict:
    """只允许删除本人的已报告会话。

    软删除隐藏记录、统计、错题和分享，但保留会话行以继续占用当日额度；
    否则用户可以靠“生成后删除”绕过每日 3 组限制。
    """
    session = await store.get(session_id)
    if session is None:
        raise AppError(NOT_FOUND, "会话不存在", http_status=404)
    if session.ownerOpenid != openid:
        raise AppError(FORBIDDEN, "无权删除该会话", http_status=403)
    if session.status != "reported" or session.report is None:
        raise AppError(NOT_FOUND, "会话不存在", http_status=404)
    deleted = await store.soft_delete_session(session_id)
    if not deleted:
        raise AppError(NOT_FOUND, "会话不存在", http_status=404)
    return {"deleted": True}
