"""错题本接口：GET /wrong-questions、GET /wrong-questions/{sessionId}/{questionId}。"""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_current_openid, get_store
from app.schemas.api import RemoveWrongQuestionsRequest
from app.services.wrongbook_service import get_wrong_detail, get_wrong_questions, remove_wrong_questions
from app.storage.base import SessionStore

router = APIRouter(prefix="/wrong-questions", tags=["wrongbook"])


@router.get("")
async def list_wrong_questions(
    openid: Annotated[str, Depends(get_current_openid)],
    store: Annotated[SessionStore, Depends(get_store)],
) -> dict:
    data = await get_wrong_questions(store, openid)
    return {"ok": True, "data": data}


@router.post("/remove")
async def remove_wrong_question_items(
    payload: RemoveWrongQuestionsRequest,
    openid: Annotated[str, Depends(get_current_openid)],
    store: Annotated[SessionStore, Depends(get_store)],
) -> dict:
    data = await remove_wrong_questions(store, openid, payload.items)
    return {"ok": True, "data": data}


@router.get("/{session_id}/{question_id}")
async def wrong_question_detail(
    session_id: str,
    question_id: str,
    openid: Annotated[str, Depends(get_current_openid)],
    store: Annotated[SessionStore, Depends(get_store)],
) -> dict:
    data = await get_wrong_detail(store, openid, session_id, question_id)
    return {"ok": True, "data": data}
