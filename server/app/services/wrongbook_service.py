"""services/wrongbook_service.py · 错题本列表 / 详情。"""

from app.domain.errors import FORBIDDEN, NOT_FOUND, AppError


async def get_wrong_questions(store, openid: str) -> dict:
    return await store.get_wrong_items(openid)


async def get_wrong_detail(store, openid: str, session_id: str, question_id: str) -> dict:
    session = await store.get(session_id)
    if session is None:
        raise AppError(NOT_FOUND, "会话不存在", http_status=404)
    if session.ownerOpenid != openid:
        raise AppError(FORBIDDEN, "无权访问该会话", http_status=403)
    detail = await store.get_wrong_detail(openid, session_id, question_id)
    if detail is None:
        raise AppError(NOT_FOUND, "该题不在错题本中", http_status=404)
    return detail


async def remove_wrong_questions(store, openid: str, items) -> dict:
    removed = await store.dismiss_wrong_items(openid, [(item.sessionId, item.questionId) for item in items])
    return {"removed": removed}
