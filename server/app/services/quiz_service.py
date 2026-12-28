"""services/quiz_service.py · 出题编排：校验 → LLM（重试 1 次，总预算内）→ 校验/洗牌 → 存会话。"""

import asyncio
import time
import uuid
from collections.abc import Callable
from datetime import UTC, datetime

from app.config import get_settings
from app.domain.errors import GENERATION_EMPTY, LLM_BAD_OUTPUT, LLM_TIMEOUT, AppError
from app.domain.validate import validate_question_set, validate_topic
from app.llm.prompts import QUIZ_PROMPT_VERSION
from app.schemas.api import StartQuizRequest
from app.schemas.session import AiCallLog, Failure, Session, Usage
from app.storage.base import SessionStore

TOTAL_BUDGET_S = 42.0
MIN_REMAINING_FOR_RETRY_S = 8.0
MAX_ATTEMPTS = 2

DIFFICULTY_LABELS = {"easy": "基础", "medium": "中等", "hard": "进阶"}

QuizRunner = Callable[[dict], dict]


def _usage_from_raw(raw) -> Usage:
    meta = getattr(raw, "usage_metadata", None) or {}
    prompt_tokens = int(meta.get("input_tokens") or 0)
    completion_tokens = int(meta.get("output_tokens") or 0)
    total_tokens = int(meta.get("total_tokens") or (prompt_tokens + completion_tokens))
    return Usage(promptTokens=prompt_tokens, completionTokens=completion_tokens, totalTokens=total_tokens)


def _public_question(q) -> dict:
    return {
        "id": q.id,
        "index": q.index,
        "type": q.type,
        "stem": q.stem,
        "options": [o.model_dump() for o in q.options],
    }


def build_start_response(session: Session) -> dict:
    """POST /quiz/start 的 data 部分（不含 answerKey / explanation / knowledgePoint）。"""
    return {
        "sessionId": session.sessionId,
        "status": session.status,
        "actualCount": session.actualCount,
        "total": session.requestedCount,
        "questions": [_public_question(q) for q in session.questions],
        "disclaimer": None,
    }


def _classify_exception(exc: Exception) -> tuple[str, str, str, bool]:
    """返回 (outcome, code, message, retryable)。"""
    name = type(exc).__name__
    if isinstance(exc, TimeoutError) or "Timeout" in name:
        return "timeout", LLM_TIMEOUT, "生成超时了，点我再试一次", True
    status = getattr(exc, "status_code", None)
    if status is not None:
        if status == 429 or status >= 500:
            return "http_error", LLM_BAD_OUTPUT, "出题服务繁忙，请稍后再试", True
        return "http_error", LLM_BAD_OUTPUT, "出题服务暂时不可用，请稍后再试", True
    return "http_error", LLM_BAD_OUTPUT, "出题服务暂时不可用，请稍后再试", True


async def start_quiz(
    store: SessionStore,
    openid: str,
    req: StartQuizRequest,
    runner: QuizRunner,
) -> dict:
    topic = validate_topic(req.topic)
    settings = get_settings()

    existing = await store.find_by_request_id(openid, req.requestId)
    if existing is not None and existing.status in ("ready", "completed", "reported"):
        return build_start_response(existing)

    now = datetime.now(UTC)
    session = Session(
        sessionId=uuid.uuid4().hex,
        ownerOpenid=openid,
        requestId=req.requestId,
        topic=topic,
        difficulty=req.difficulty,
        requestedCount=req.count,
        status="generating",
        model=settings.LLM_MODEL,
        promptVersion=QUIZ_PROMPT_VERSION,
        createdAt=now,
        updatedAt=now,
    )
    await store.create(session)

    payload = {"topic": topic, "count": req.count, "difficulty": DIFFICULTY_LABELS[req.difficulty]}
    deadline = time.monotonic() + TOTAL_BUDGET_S
    last_code = LLM_BAD_OUTPUT
    last_message = "出题没成功，请稍后再试"

    for attempt in range(1, MAX_ATTEMPTS + 1):
        if attempt > 1 and (deadline - time.monotonic()) < MIN_REMAINING_FOR_RETRY_S:
            break

        started = time.monotonic()
        outcome = "ok"
        error_code: str | None = None
        usage = Usage()
        parsed = None
        parsing_error = None
        raw = None
        try:
            result = await asyncio.to_thread(runner, payload)
            raw = result.get("raw")
            parsed = result.get("parsed")
            parsing_error = result.get("parsing_error")
            usage = _usage_from_raw(raw)
        except Exception as exc:  # noqa: BLE001
            outcome, code, message, _ = _classify_exception(exc)
            error_code = code
            last_code, last_message = code, message
            await _log_attempt(store, session, openid, attempt, started, usage, outcome, error_code)
            continue

        latency_ms = int((time.monotonic() - started) * 1000)
        if parsed is None or parsing_error is not None:
            await _log_attempt(
                store, session, openid, attempt, started, usage, "invalid_json", LLM_BAD_OUTPUT, latency_ms
            )
            last_code, last_message = LLM_BAD_OUTPUT, "出题没成功，请稍后再试"
            continue

        valid = validate_question_set(parsed.questions, req.count)
        if not valid:
            await _log_attempt(
                store, session, openid, attempt, started, usage, "schema_invalid", GENERATION_EMPTY, latency_ms
            )
            last_code, last_message = GENERATION_EMPTY, "这次没挑出合格的题目，请再试一次"
            continue

        # 成功
        session.questions = valid
        session.actualCount = len(valid)
        session.status = "ready"
        session.updatedAt = datetime.now(UTC)
        session.usage = _add_usage(session.usage, usage)
        await store.save(session)
        await _log_attempt(store, session, openid, attempt, started, usage, "ok", None, latency_ms)
        return build_start_response(session)

    session.status = "failed"
    session.failure = Failure(stage="generate", code=last_code, message=last_message)
    session.updatedAt = datetime.now(UTC)
    await store.save(session)
    http_status = 504 if last_code == LLM_TIMEOUT else 502
    raise AppError(last_code, last_message, retryable=True, http_status=http_status)


def _add_usage(a: Usage, b: Usage) -> Usage:
    return Usage(
        promptTokens=a.promptTokens + b.promptTokens,
        completionTokens=a.completionTokens + b.completionTokens,
        totalTokens=a.totalTokens + b.totalTokens,
    )


async def _log_attempt(
    store: SessionStore,
    session: Session,
    openid: str,
    attempt: int,
    started: float,
    usage: Usage,
    outcome: str,
    error_code: str | None,
    latency_ms: int | None = None,
) -> None:
    log = AiCallLog(
        sessionId=session.sessionId,
        ownerOpenidTail=openid[-4:],
        purpose="generate",
        attempt=attempt,
        model=session.model,
        promptVersion=QUIZ_PROMPT_VERSION,
        latencyMs=latency_ms if latency_ms is not None else int((time.monotonic() - started) * 1000),
        usage=usage,
        outcome=outcome,
        errorCode=error_code,
        createdAt=datetime.now(UTC),
    )
    await store.append_ai_log(log)
