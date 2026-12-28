"""POST /quiz/start。"""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_current_openid, get_store
from app.schemas.api import StartQuizRequest, SubmitAnswerRequest
from app.services.quiz_service import QuizRunner, start_quiz, submit_answer
from app.storage.base import SessionStore

router = APIRouter(prefix="/quiz", tags=["quiz"])


def get_quiz_runner(request: Request) -> QuizRunner:
    return request.app.state.quiz_runner


@router.post("/start")
async def quiz_start(
    body: StartQuizRequest,
    openid: Annotated[str, Depends(get_current_openid)],
    store: Annotated[SessionStore, Depends(get_store)],
    runner: Annotated[QuizRunner, Depends(get_quiz_runner)],
) -> dict:
    data = await start_quiz(store, openid, body, runner)
    return {"ok": True, "data": data}


@router.post("/{session_id}/answer")
async def quiz_answer(
    session_id: str,
    body: SubmitAnswerRequest,
    openid: Annotated[str, Depends(get_current_openid)],
    store: Annotated[SessionStore, Depends(get_store)],
) -> dict:
    data = await submit_answer(store, openid, session_id, body)
    return {"ok": True, "data": data}
