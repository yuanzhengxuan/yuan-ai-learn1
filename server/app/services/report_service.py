"""services/report_service.py · 复盘报告：代码统计 + LLM 总结 + 规则兜底 + 幂等。"""

import asyncio
import json
import time
from collections.abc import Callable
from datetime import UTC, datetime

from app.config import get_settings
from app.domain.errors import FORBIDDEN, INCOMPLETE, LLM_BAD_OUTPUT, NOT_FOUND, AppError
from app.domain.scoring import duration_ms, score_pct, weak_points
from app.llm.prompts import REPORT_PROMPT_VERSION
from app.schemas.session import AiCallLog, Report, Session, Usage
from app.storage.base import SessionStore

REPORT_TOTAL_BUDGET_S = 30.0
MIN_REMAINING_FOR_RETRY_S = 5.0
MAX_ATTEMPTS = 2
SUMMARY_MAX_ITEMS = 5
SUMMARY_MAX_LEN = 60

DIFFICULTY_LABELS = {"easy": "基础", "medium": "中等", "hard": "进阶"}

ReportRunner = Callable[[dict], dict]


def _usage_from_raw(raw) -> Usage:
    meta = getattr(raw, "usage_metadata", None) or {}
    prompt_tokens = int(meta.get("input_tokens") or 0)
    completion_tokens = int(meta.get("output_tokens") or 0)
    total_tokens = int(meta.get("total_tokens") or (prompt_tokens + completion_tokens))
    return Usage(promptTokens=prompt_tokens, completionTokens=completion_tokens, totalTokens=total_tokens)


def _build_report_input(session: Session, correct_count: int, score: int, dur: int) -> dict:
    answers_by_q = {a.questionId: a for a in session.answers}
    wrong = []
    for q in session.questions:
        a = answers_by_q.get(q.id)
        if a is None or a.correct:
            continue
        your = next((o.text for o in q.options if o.key == a.selectedKey), a.selectedKey)
        right = next((o.text for o in q.options if o.key == q.answerKey), q.answerKey)
        wrong.append(
            {
                "stem": q.stem,
                "yourAnswer": your,
                "correctAnswer": right,
                "knowledgePoint": q.knowledgePoint,
                "explanation": q.explanation,
            }
        )
    return {
        "topic": session.topic,
        "difficulty": DIFFICULTY_LABELS.get(session.difficulty, "中等"),
        "total": session.actualCount,
        "correctCount": correct_count,
        "scorePct": score,
        "durationMs": dur,
        "wrongQuestions": wrong,
    }


def build_report_response(session: Session) -> dict:
    report = session.report
    assert report is not None
    answers_by_q = {a.questionId: a for a in session.answers}
    details = []
    for q in session.questions:
        a = answers_by_q.get(q.id)
        details.append(
            {
                "questionId": q.id,
                "index": q.index,
                "type": q.type,
                "stem": q.stem,
                "options": [o.model_dump() for o in q.options],
                "selectedKey": a.selectedKey if a else None,
                "correctKey": q.answerKey,
                "correct": a.correct if a else False,
                "explanation": q.explanation,
                "knowledgePoint": q.knowledgePoint,
                "elapsedMs": a.elapsedMs if a else 0,
            }
        )
    generated = report.generatedAt.astimezone(UTC).isoformat().replace("+00:00", "Z")
    return {
        "sessionId": session.sessionId,
        "topic": session.topic,
        "difficulty": session.difficulty,
        "total": session.actualCount,
        "requestedCount": session.requestedCount,
        "source": session.source,
        "knowledgePoints": session.knowledgePoints,
        "correctCount": report.correctCount,
        "scorePct": report.scorePct,
        "durationMs": report.durationMs,
        "summary": report.summary,
        "summarySource": report.summarySource,
        "weakPoints": [w.model_dump() for w in report.weakPoints],
        "details": details,
        "generatedAt": generated,
        "disclaimer": None,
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
) -> None:
    log = AiCallLog(
        sessionId=session.sessionId,
        ownerOpenidTail=openid[-4:],
        purpose="report",
        attempt=attempt,
        model=session.model or get_settings().LLM_MODEL,
        promptVersion=REPORT_PROMPT_VERSION,
        latencyMs=int((time.monotonic() - started) * 1000),
        usage=usage,
        outcome=outcome,
        errorCode=error_code,
        createdAt=datetime.now(UTC),
    )
    await store.append_ai_log(log)


async def generate_report(
    store: SessionStore,
    openid: str,
    session_id: str,
    runner: ReportRunner,
) -> dict:
    session = await store.get(session_id)
    if session is None:
        raise AppError(NOT_FOUND, "会话不存在", http_status=404)
    if session.ownerOpenid != openid:
        raise AppError(FORBIDDEN, "无权访问该会话", http_status=403)
    if session.report is not None:
        return build_report_response(session)
    if session.actualCount <= 0 or len(session.answers) < session.actualCount:
        raise AppError(INCOMPLETE, "还有题目没答完，先答完再看报告", http_status=409)

    correct_count = sum(1 for a in session.answers if a.correct)
    score = score_pct(correct_count, session.actualCount)
    dur = duration_ms(session.answers)
    weak = weak_points(session.questions, session.answers)

    payload = {
        "report_input_json": json.dumps(
            _build_report_input(session, correct_count, score, dur), ensure_ascii=False
        )
    }
    deadline = time.monotonic() + REPORT_TOTAL_BUDGET_S
    summary: list[str] | None = None
    summary_source = "fallback"

    for attempt in range(1, MAX_ATTEMPTS + 1):
        if attempt > 1 and (deadline - time.monotonic()) < MIN_REMAINING_FOR_RETRY_S:
            break
        started = time.monotonic()
        usage = Usage()
        try:
            result = await asyncio.to_thread(runner, payload)
            raw = result.get("raw")
            parsed = result.get("parsed")
            parsing_error = result.get("parsing_error")
            usage = _usage_from_raw(raw)
        except Exception:  # noqa: BLE001
            await _log_attempt(store, session, openid, attempt, started, usage, "timeout", LLM_BAD_OUTPUT)
            continue

        if parsed is None or parsing_error is not None:
            await _log_attempt(store, session, openid, attempt, started, usage, "invalid_json", LLM_BAD_OUTPUT)
            continue

        items = [s.strip() for s in (getattr(parsed, "summary", None) or []) if isinstance(s, str) and s.strip()]
        items = [s for s in items if len(s) <= SUMMARY_MAX_LEN][:SUMMARY_MAX_ITEMS]
        if not items:
            await _log_attempt(store, session, openid, attempt, started, usage, "schema_invalid", LLM_BAD_OUTPUT)
            continue

        summary = items
        summary_source = "ai"
        session.usage = Usage(
            promptTokens=session.usage.promptTokens + usage.promptTokens,
            completionTokens=session.usage.completionTokens + usage.completionTokens,
            totalTokens=session.usage.totalTokens + usage.totalTokens,
        )
        await _log_attempt(store, session, openid, attempt, started, usage, "ok", None)
        break

    if summary is None:
        weak_names = "、".join(w.knowledgePoint for w in weak) or "暂无"
        summary = [
            f"本次共 {session.actualCount} 题，答对 {correct_count} 题，正确率 {score}%。",
            f"薄弱知识点：{weak_names}。",
        ]
        summary_source = "fallback"

    now = datetime.now(UTC)
    session.report = Report(
        summary=summary,
        summarySource=summary_source,
        weakPoints=weak,
        correctCount=correct_count,
        scorePct=score,
        durationMs=dur,
        generatedAt=now,
        promptVersion=REPORT_PROMPT_VERSION,
    )
    session.reportGeneratedAt = now
    session.status = "reported"
    session.durationMs = dur
    session.updatedAt = now
    await store.save(session)
    return build_report_response(session)
