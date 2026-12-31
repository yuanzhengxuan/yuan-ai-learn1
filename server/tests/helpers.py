"""测试辅助：独立事件循环 + 独立异步引擎访问 MySQL 测试库；构造测试会话。"""

import asyncio
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import get_settings
from app.db.models import AiCallLogModel
from app.schemas.session import Answer, Option, Question, Report, Session, Usage, WeakPoint
from app.storage.mysql_store import MySqlStore


def _with_store(fn):
    async def run():
        engine = create_async_engine(get_settings().TEST_DATABASE_URL)
        store = MySqlStore(engine)
        try:
            return await fn(store)
        finally:
            await engine.dispose()

    return asyncio.run(run())


def get_stored(session_id: str) -> Session | None:
    return _with_store(lambda s: s.get(session_id))


def create_stored(session: Session) -> None:
    _with_store(lambda s: s.create(session))


def get_ai_logs(session_id: str | None = None) -> list[AiCallLogModel]:
    async def run():
        engine = create_async_engine(get_settings().TEST_DATABASE_URL)
        maker = async_sessionmaker(engine, expire_on_commit=False)
        try:
            async with maker() as db:
                q = select(AiCallLogModel).order_by(AiCallLogModel.id)
                if session_id is not None:
                    q = q.where(AiCallLogModel.session_id == session_id)
                return list((await db.execute(q)).scalars().all())
        finally:
            await engine.dispose()

    return asyncio.run(run())


def make_reported_session(
    *,
    sid: str,
    openid: str,
    request_id: str,
    finished_at: datetime,
    topic: str = "TCP 三次握手",
    difficulty: str = "medium",
    total: int = 5,
    correct_count: int = 4,
    duration_ms: int = 60000,
    wrong_kps: tuple[str, ...] = (),
    stem_prefix: str = "",
    question_kps: tuple[str, ...] | None = None,
) -> Session:
    """构造一个已生成报告的会话（用于列表/统计/错题测试）。"""
    questions: list[Question] = []
    answers: list[Answer] = []
    wrong_idx = 0
    for i in range(total):
        qid = f"q{i + 1}"
        if question_kps is not None:
            kp = question_kps[i]
        else:
            kp = f"知识点{i + 1}"
            if i >= correct_count:
                kp = wrong_kps[wrong_idx] if wrong_idx < len(wrong_kps) else kp
                wrong_idx += 1
        questions.append(
            Question(
                id=qid,
                index=i,
                type="single",
                stem=f"{stem_prefix}第 {i + 1} 道独立完整的题干内容？",
                options=[
                    Option(key="A", text=f"选项甲{i + 1}"),
                    Option(key="B", text=f"选项乙{i + 1}"),
                    Option(key="C", text=f"选项丙{i + 1}"),
                    Option(key="D", text=f"选项丁{i + 1}"),
                ],
                answerKey="A",
                explanation="解析内容说明正确理由与常见错误。",
                knowledgePoint=kp,
            )
        )
        correct = i < correct_count
        answers.append(
            Answer(
                questionId=qid,
                selectedKey="A" if correct else "B",
                elapsedMs=1000,
                correct=correct,
                answeredAt=finished_at,
            )
        )
    score = round(correct_count / total * 100) if total else 0
    weak: dict[str, int] = {}
    for a, q in zip(answers, questions, strict=True):
        if not a.correct:
            weak[q.knowledgePoint] = weak.get(q.knowledgePoint, 0) + 1
    weak_points = [WeakPoint(knowledgePoint=k, wrongCount=v) for k, v in weak.items()]
    return Session(
        sessionId=sid,
        ownerOpenid=openid,
        requestId=request_id,
        topic=topic,
        difficulty=difficulty,
        requestedCount=total,
        actualCount=total,
        status="reported",
        questions=questions,
        answers=answers,
        report=Report(
            summary=["要点一", "要点二"],
            summarySource="fallback",
            weakPoints=weak_points,
            correctCount=correct_count,
            scorePct=score,
            durationMs=duration_ms,
            generatedAt=finished_at,
            promptVersion="m0-r-v1",
        ),
        durationMs=duration_ms,
        model="deepseek-chat",
        promptVersion="m0-q-v1",
        usage=Usage(),
        createdAt=finished_at,
        updatedAt=finished_at,
        reportGeneratedAt=finished_at,
    )
