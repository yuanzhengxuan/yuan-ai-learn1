"""S3 每日 3 组额度集成测试：拦截 / 失败不扣 / 幂等 / 过期 generating / 跨日 / 并发。"""

import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import create_async_engine

from app.config import get_settings
from app.domain.errors import AppError
from app.domain.quota import beijing_day_bounds
from app.main import app
from app.schemas.llm import LLMOption, LLMQuestion, QuizLLMOutput
from app.schemas.session import Session
from app.storage.mysql_store import MySqlStore
from tests.helpers import create_stored


class FakeRaw:
    usage_metadata = {"input_tokens": 10, "output_tokens": 20, "total_tokens": 30}


def _llm_q(i):
    return LLMQuestion(
        type="single",
        stem=f"第 {i} 道独立完整的题干内容？",
        options=[
            LLMOption(key="A", text=f"选项甲{i}"),
            LLMOption(key="B", text=f"选项乙{i}"),
            LLMOption(key="C", text=f"选项丙{i}"),
            LLMOption(key="D", text=f"选项丁{i}"),
        ],
        answerKey="A",
        explanation="这是一段合格且不超过两百字的解析内容，说明为什么对以及容易错在哪里。",
        knowledgePoint=f"知识点{i}",
    )


class FakeRunner:
    def __init__(self, responses=None):
        self.responses = responses
        self.calls = 0

    def __call__(self, payload):
        self.calls += 1
        if self.responses is not None:
            r = self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]
            if isinstance(r, Exception):
                raise r
            return r
        return {
            "raw": FakeRaw(),
            "parsed": QuizLLMOutput(questions=[_llm_q(i) for i in range(1, 6)]),
            "parsing_error": None,
        }


def _login(client, runner=None):
    if runner is not None:
        app.state.quiz_runner = runner
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    return {"Authorization": f"Bearer {token}"}


def _start(client, headers, rid):
    return client.post(
        "/api/v1/quiz/start",
        json={"requestId": rid, "topic": "TCP 三次握手", "difficulty": "medium", "count": 5},
        headers=headers,
    )


def _me(client, headers):
    return client.get("/api/v1/users/me", headers=headers).json()["data"]


def test_quota_blocks_fourth_generation(client):
    runner = FakeRunner()
    headers = _login(client, runner)
    for i in range(1, 4):
        resp = _start(client, headers, f"req-q-{i}")
        assert resp.status_code == 200
        assert resp.json()["data"]["quota"]["remaining"] == 3 - i

    resp = _start(client, headers, "req-q-4")
    assert resp.status_code == 429
    err = resp.json()["error"]
    assert err["code"] == "QUOTA_EXCEEDED"
    assert err["retryable"] is False
    assert runner.calls == 3
    me = _me(client, headers)
    assert me["quota"]["used"] == 3 and me["quota"]["remaining"] == 0


def test_failed_generation_does_not_consume_quota(client):
    bad = {"raw": FakeRaw(), "parsed": None, "parsing_error": ValueError("bad json")}
    runner = FakeRunner([bad, bad])
    headers = _login(client, runner)
    resp = _start(client, headers, "req-fail")
    assert resp.status_code == 502
    me = _me(client, headers)
    assert me["quota"]["used"] == 0 and me["quota"]["remaining"] == 3
    # 同一 requestId 重试（失败会话释放）可以重新生成
    app.state.quiz_runner = FakeRunner()
    resp = _start(client, headers, "req-fail")
    assert resp.status_code == 200
    me = _me(client, headers)
    assert me["quota"]["used"] == 1 and me["quota"]["remaining"] == 2


def test_idempotent_request_does_not_consume_extra_quota(client):
    runner = FakeRunner()
    headers = _login(client, runner)
    a = _start(client, headers, "req-same").json()["data"]
    b = _start(client, headers, "req-same").json()["data"]
    assert a["sessionId"] == b["sessionId"]
    assert runner.calls == 1
    me = _me(client, headers)
    assert me["quota"]["used"] == 1


def test_stale_generating_not_counted_but_fresh_generating_counted(client):
    headers = _login(client)
    openid = get_settings().DEV_FAKE_OPENID
    now = datetime.now(UTC)
    # 10 分钟前的 generating（失效）不占额度
    stale = Session(
        sessionId="s-stale",
        ownerOpenid=openid,
        requestId="r-stale",
        topic="旧任务",
        status="generating",
        createdAt=now - timedelta(minutes=10),
        updatedAt=now - timedelta(minutes=10),
    )
    create_stored(stale)
    app.state.quiz_runner = FakeRunner()
    assert _start(client, headers, "req-after-stale").status_code == 200
    assert _me(client, headers)["quota"]["used"] == 1

    # 再插入 2 个新鲜的 generating（预占中）→ 达到 3 → 拦截
    for i in range(2):
        fresh = Session(
            sessionId=f"s-fresh-{i}",
            ownerOpenid=openid,
            requestId=f"r-fresh-{i}",
            topic="进行中",
            status="generating",
            createdAt=datetime.now(UTC),
            updatedAt=datetime.now(UTC),
        )
        create_stored(fresh)
    resp = _start(client, headers, "req-blocked")
    assert resp.status_code == 429
    assert resp.json()["error"]["code"] == "QUOTA_EXCEEDED"


def test_yesterday_sessions_not_counted(client):
    headers = _login(client)
    openid = get_settings().DEV_FAKE_OPENID
    now = datetime.now(UTC)
    start, _ = beijing_day_bounds(now)
    yesterday = start - timedelta(hours=1)
    for i in range(3):
        s = Session(
            sessionId=f"s-y-{i}",
            ownerOpenid=openid,
            requestId=f"r-y-{i}",
            topic="昨天的闯关",
            status="reported",
            createdAt=yesterday,
            updatedAt=yesterday,
            reportGeneratedAt=yesterday,
        )
        create_stored(s)
    app.state.quiz_runner = FakeRunner()
    resp = _start(client, headers, "req-today")
    assert resp.status_code == 200
    assert _me(client, headers)["quota"]["used"] == 1


def test_concurrent_reserve_only_one_succeeds(client):
    _login(client)
    openid = get_settings().DEV_FAKE_OPENID
    now = datetime.now(UTC)
    # 先占用 2 组（只剩 1 组）
    for i in range(2):
        create_stored(
            Session(
                sessionId=f"s-used-{i}",
                ownerOpenid=openid,
                requestId=f"r-used-{i}",
                topic="已用",
                status="reported",
                createdAt=now,
                updatedAt=now,
            )
        )

    async def run():
        engine = create_async_engine(get_settings().TEST_DATABASE_URL)
        store = MySqlStore(engine)
        day_start, day_end = beijing_day_bounds(now)
        stale_before = now - timedelta(seconds=300)
        try:
            def mk(idx):
                return Session(
                    sessionId=f"s-race-{idx}",
                    ownerOpenid=openid,
                    requestId=f"r-race-{idx}",
                    topic="并发",
                    status="generating",
                    createdAt=now,
                    updatedAt=now,
                )

            results = await asyncio.gather(
                store.reserve_generation(openid, mk(1), day_start, day_end, stale_before, 3),
                store.reserve_generation(openid, mk(2), day_start, day_end, stale_before, 3),
                return_exceptions=True,
            )
            return results
        finally:
            await engine.dispose()

    results = asyncio.run(run())
    ok = [r for r in results if isinstance(r, int)]
    errs = [r for r in results if isinstance(r, AppError)]
    assert len(ok) == 1
    assert len(errs) == 1 and errs[0].code == "QUOTA_EXCEEDED"
