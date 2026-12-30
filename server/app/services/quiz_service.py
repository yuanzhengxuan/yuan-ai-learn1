"""services/quiz_service.py · 出题编排：校验 → LLM（重试 1 次，总预算内）→ 校验/洗牌 → 存会话。"""

import asyncio
import time
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.domain.errors import (
    FORBIDDEN,
    GENERATION_EMPTY,
    INVALID_INPUT,
    LLM_BAD_OUTPUT,
    LLM_TIMEOUT,
    NOT_FOUND,
    RATE_LIMITED,
    AppError,
)
from app.domain.quota import beijing_day_bounds, compute_quota
from app.domain.scoring import clamp_elapsed, duration_ms, is_correct
from app.domain.validate import validate_knowledge_points, validate_question_set, validate_topic
from app.llm.prompts import QUIZ_PROMPT_VERSION
from app.schemas.api import StartQuizRequest, SubmitAnswerRequest
from app.schemas.session import AiCallLog, Answer, Failure, Session, Usage
from app.services.quota_service import get_quota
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


def build_start_response(session: Session, quota: dict | None = None) -> dict:
    """POST /quiz/start 的 data 部分（不含 answerKey / explanation / knowledgePoint）。"""
    data = {
        "sessionId": session.sessionId,
        "status": session.status,
        "actualCount": session.actualCount,
        "total": session.requestedCount,
        "questions": [_public_question(q) for q in session.questions],
        "disclaimer": None,
    }
    if quota is not None:
        data["quota"] = quota
    return data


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


def _weak_instruction(kps: list[str]) -> str:
    if not kps:
        return ""
    names = "、".join(kps)
    return (
        "\n\n# 再练要求\n"
        "本次是薄弱点再练：请围绕以下知识点换一种问法出题，不要直接照搬原题；"
        f"每题的 knowledgePoint 必须取自以下知识点之一：{names}"
    )


async def start_quiz(
    store: SessionStore,
    openid: str,
    req: StartQuizRequest,
    runner: QuizRunner,
) -> dict:
    if req.source == "weak_points":
        kps = validate_knowledge_points(req.knowledgePoints)
        topic = f"薄弱点再练：{'、'.join(kps)}"
    else:
        kps = []
        topic = validate_topic(req.topic)
    settings = get_settings()

    existing = await store.find_by_request_id(openid, req.requestId)
    if existing is not None:
        if existing.status in ("ready", "completed", "reported"):
            return build_start_response(existing, quota=await get_quota(store, openid))
        if existing.status == "generating":
            raise AppError(RATE_LIMITED, "正在生成中，请稍候", retryable=True, http_status=429)
        # failed：释放 requestId 后重新生成（失败不占额度）
        await store.delete(existing.sessionId)

    now = datetime.now(UTC)
    session = Session(
        sessionId=uuid.uuid4().hex,
        ownerOpenid=openid,
        requestId=req.requestId,
        topic=topic,
        difficulty=req.difficulty,
        requestedCount=req.count,
        status="generating",
        source=req.source,
        knowledgePoints=kps,
        model=settings.LLM_MODEL,
        promptVersion=QUIZ_PROMPT_VERSION,
        createdAt=now,
        updatedAt=now,
    )
    day_start, day_end = beijing_day_bounds(now)
    stale_before = now - timedelta(seconds=settings.GENERATING_STALE_SECONDS)
    try:
        used_after = await store.reserve_generation(
            openid,
            session,
            day_start,
            day_end,
            stale_before,
            settings.DAILY_GROUP_LIMIT,
            hourly_since=now - timedelta(hours=1),
            hourly_limit=settings.HOURLY_LIMIT_PER_OPENID,
            daily_session_cap=settings.DAILY_SESSION_CAP,
        )
    except IntegrityError:
        existing = await store.find_by_request_id(openid, req.requestId)
        if existing is not None and existing.status in ("ready", "completed", "reported"):
            return build_start_response(existing, quota=await get_quota(store, openid))
        raise AppError(RATE_LIMITED, "正在生成中，请稍候", retryable=True, http_status=429) from None
    quota = compute_quota(used_after, settings.DAILY_GROUP_LIMIT, now)

    payload = {
        "topic": topic,
        "count": req.count,
        "difficulty": DIFFICULTY_LABELS[req.difficulty],
        "knowledgePoints": kps,
        "weak_instruction": _weak_instruction(kps),
    }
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
        return build_start_response(session, quota=quota)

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


async def submit_answer(
    store: SessionStore,
    openid: str,
    session_id: str,
    req: SubmitAnswerRequest,
) -> dict:
    """提交一题：归属/题目/选项校验 → 服务端判定 → 幂等写入 → 返回判定与解析。"""
    session = await store.get(session_id)
    if session is None:
        raise AppError(NOT_FOUND, "会话不存在", http_status=404)
    if session.ownerOpenid != openid:
        raise AppError(FORBIDDEN, "无权访问该会话", http_status=403)

    question = next((q for q in session.questions if q.id == req.questionId), None)
    if question is None:
        raise AppError(INVALID_INPUT, "题目不存在", http_status=400)
    selected = (req.selectedKey or "").strip().upper()
    if selected not in {o.key for o in question.options}:
        raise AppError(INVALID_INPUT, "选项不合法", http_status=400)

    existing = next((a for a in session.answers if a.questionId == req.questionId), None)
    if existing is not None:
        answer = existing
    else:
        now = datetime.now(UTC)
        answer = Answer(
            questionId=question.id,
            selectedKey=selected,
            elapsedMs=clamp_elapsed(req.elapsedMs),
            correct=is_correct(selected, question.answerKey),
            answeredAt=now,
        )
        session.answers.append(answer)
        session.updatedAt = now
        if len(session.answers) >= session.actualCount:
            session.status = "completed"
            session.durationMs = duration_ms(session.answers)
        await store.save(session)

    answered_count = len(session.answers)
    return {
        "questionId": question.id,
        "correct": answer.correct,
        "correctKey": question.answerKey,
        "explanation": question.explanation,
        "knowledgePoint": question.knowledgePoint,
        "answeredCount": answered_count,
        "total": session.actualCount,
        "isLast": answered_count >= session.actualCount,
    }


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
