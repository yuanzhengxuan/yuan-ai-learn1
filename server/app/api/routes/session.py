"""GET /sessions/{sessionId} · 断点恢复（脱敏）。"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_current_openid, get_store
from app.domain.errors import FORBIDDEN, INVALID_INPUT, NOT_FOUND, AppError
from app.schemas.session import Session
from app.services.history_service import delete_history
from app.services.report_service import build_report_response
from app.services.share_service import create_share
from app.storage.base import SessionStore

router = APIRouter(prefix="/sessions", tags=["session"])


def public_question(q, answer=None) -> dict:
    """未作答不下发 answerKey / explanation / knowledgePoint；已作答附判定与解析。"""
    d = {
        "id": q.id,
        "index": q.index,
        "type": q.type,
        "stem": q.stem,
        "options": [o.model_dump() for o in q.options],
    }
    if answer is not None:
        d.update(
            {
                "selectedKey": answer.selectedKey,
                "correctKey": q.answerKey,
                "correct": answer.correct,
                "explanation": q.explanation,
                "knowledgePoint": q.knowledgePoint,
                "elapsedMs": answer.elapsedMs,
            }
        )
    return d


def serialize_session(session: Session) -> dict:
    answers_by_q = {a.questionId: a for a in session.answers}
    data = {
        "sessionId": session.sessionId,
        "status": session.status,
        "topic": session.topic,
        "difficulty": session.difficulty,
        "requestedCount": session.requestedCount,
        "actualCount": session.actualCount,
        "questions": [public_question(q, answers_by_q.get(q.id)) for q in session.questions],
        "answers": [a.model_dump(mode="json") for a in session.answers],
    }
    if session.report is not None:
        data["report"] = build_report_response(session)
    return data


@router.get("")
async def list_sessions(
    openid: Annotated[str, Depends(get_current_openid)],
    store: Annotated[SessionStore, Depends(get_store)],
    limit: int = Query(default=20, ge=1, le=50),
    cursor: str | None = None,
) -> dict:
    try:
        items, next_cursor = await store.list_reported(openid, limit, cursor)
    except ValueError:
        raise AppError(INVALID_INPUT, "分页参数不合法", http_status=400) from None
    return {"ok": True, "data": {"items": items, "nextCursor": next_cursor}}


@router.post("/{session_id}/share")
async def create_session_share(
    session_id: str,
    openid: Annotated[str, Depends(get_current_openid)],
    store: Annotated[SessionStore, Depends(get_store)],
) -> dict:
    data = await create_share(store, openid, session_id)
    return {"ok": True, "data": data}


@router.delete("/{session_id}")
async def delete_session_record(
    session_id: str,
    openid: Annotated[str, Depends(get_current_openid)],
    store: Annotated[SessionStore, Depends(get_store)],
) -> dict:
    data = await delete_history(store, openid, session_id)
    return {"ok": True, "data": data}


@router.get("/{session_id}")
async def get_session(
    session_id: str,
    openid: Annotated[str, Depends(get_current_openid)],
    store: Annotated[SessionStore, Depends(get_store)],
) -> dict:
    session = await store.get(session_id)
    if session is None:
        raise AppError(NOT_FOUND, "会话不存在", http_status=404)
    if session.ownerOpenid != openid:
        raise AppError(FORBIDDEN, "无权访问该会话", http_status=403)
    return {"ok": True, "data": serialize_session(session)}
