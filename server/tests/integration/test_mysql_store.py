"""MySqlStore 测试：会话/题目/作答/报告往返、requestId 查找、AI 日志（MySQL 测试库）。"""

import asyncio
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import create_async_engine

from app.config import get_settings
from app.schemas.session import AiCallLog, Answer, Option, Question, Report, Session, Usage, WeakPoint
from app.storage.mysql_store import MySqlStore


def _run(coro_factory):
    async def runner():
        engine = create_async_engine(get_settings().TEST_DATABASE_URL)
        store = MySqlStore(engine)
        try:
            return await coro_factory(store)
        finally:
            await engine.dispose()

    return asyncio.run(runner())


def _now():
    return datetime.now(UTC)


def _full_session(sid="s1", openid="o1", request_id="r1"):
    now = _now()
    return Session(
        sessionId=sid,
        ownerOpenid=openid,
        requestId=request_id,
        topic="TCP 三次握手",
        difficulty="medium",
        requestedCount=5,
        actualCount=1,
        status="completed",
        questions=[
            Question(
                id="q1",
                index=0,
                type="single",
                stem="第一次握手携带的标志位是？",
                options=[
                    Option(key="A", text="SYN"),
                    Option(key="B", text="ACK"),
                    Option(key="C", text="FIN"),
                    Option(key="D", text="RST"),
                ],
                answerKey="A",
                explanation="客户端发送 SYN 请求建立连接。",
                knowledgePoint="握手标志位",
            )
        ],
        answers=[
            Answer(questionId="q1", selectedKey="B", elapsedMs=1200, correct=False, answeredAt=now),
        ],
        report=Report(
            summary=["要点一", "要点二"],
            summarySource="ai",
            weakPoints=[WeakPoint(knowledgePoint="握手标志位", wrongCount=1)],
            correctCount=0,
            scorePct=0,
            durationMs=1200,
            generatedAt=now,
            promptVersion="m0-r-v1",
        ),
        durationMs=1200,
        model="deepseek-chat",
        promptVersion="m0-q-v1",
        usage=Usage(promptTokens=100, completionTokens=200, totalTokens=300),
        createdAt=now,
        updatedAt=now,
        reportGeneratedAt=now,
    )


def test_create_get_save_roundtrip():
    async def run(store):
        s = _full_session()
        await store.create(s)
        got = await store.get("s1")
        assert got is not None
        assert got.topic == "TCP 三次握手"
        assert got.ownerOpenid == "o1"
        assert len(got.questions) == 1 and got.questions[0].answerKey == "A"
        assert len(got.answers) == 1 and got.answers[0].correct is False
        assert got.report is not None and got.report.summary == ["要点一", "要点二"]
        assert got.report.weakPoints[0].knowledgePoint == "握手标志位"
        assert got.report.generatedAt == s.report.generatedAt

        got.topic = "光合作用"
        got.answers.append(Answer(questionId="q2", selectedKey="A", elapsedMs=500, correct=True, answeredAt=_now()))
        await store.save(got)
        again = await store.get("s1")
        assert again.topic == "光合作用"
        assert len(again.answers) == 2

    _run(run)


def test_get_missing_returns_none():
    assert _run(lambda store: store.get("nope")) is None


def test_find_by_request_id():
    async def run(store):
        await store.create(_full_session("s1", "o1", "r1"))
        found = await store.find_by_request_id("o1", "r1")
        assert found is not None and found.sessionId == "s1"
        assert await store.find_by_request_id("o2", "r1") is None
        assert await store.find_by_request_id("o1", "r2") is None

    _run(run)


def test_append_ai_log():
    async def run(store):
        await store.create(_full_session("s1", "o1", "r1"))
        log = AiCallLog(
            sessionId="s1",
            ownerOpenidTail="o1"[-4:],
            purpose="generate",
            attempt=1,
            model="deepseek-chat",
            promptVersion="m0-q-v1",
            latencyMs=1234,
            usage=Usage(promptTokens=10, completionTokens=20, totalTokens=30),
            outcome="ok",
            createdAt=_now(),
        )
        await store.append_ai_log(log)

    _run(run)
    from tests.helpers import get_ai_logs

    logs = get_ai_logs("s1")
    assert len(logs) == 1
    assert logs[0].latency_ms == 1234
    assert logs[0].purpose == "generate"
