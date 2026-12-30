"""S2 保护性限流集成测试：单 openid 每小时上限 + 全局每日上限（RATE_LIMITED）。"""

from datetime import UTC, datetime, timedelta

from app.config import get_settings
from app.main import app
from app.schemas.llm import LLMOption, LLMQuestion, QuizLLMOutput
from app.schemas.session import Session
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
    def __init__(self):
        self.calls = 0

    def __call__(self, payload):
        self.calls += 1
        return {
            "raw": FakeRaw(),
            "parsed": QuizLLMOutput(questions=[_llm_q(i) for i in range(1, 6)]),
            "parsing_error": None,
        }


def _login(client):
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    return {"Authorization": f"Bearer {token}"}


def _start(client, headers, rid):
    return client.post(
        "/api/v1/quiz/start",
        json={"requestId": rid, "topic": "TCP 三次握手", "difficulty": "medium", "count": 5},
        headers=headers,
    )


def test_hourly_limit_blocks_and_does_not_call_llm(client, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "HOURLY_LIMIT_PER_OPENID", 2)
    runner = FakeRunner()
    app.state.quiz_runner = runner
    headers = _login(client)
    for i in range(2):
        assert _start(client, headers, f"req-h-{i}").status_code == 200
    resp = _start(client, headers, "req-h-3")
    assert resp.status_code == 429
    err = resp.json()["error"]
    assert err["code"] == "RATE_LIMITED"
    assert err["retryable"] is True
    assert runner.calls == 2


def test_hourly_window_ignores_old_sessions_and_failed(client, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "HOURLY_LIMIT_PER_OPENID", 1)
    headers = _login(client)
    openid = s.DEV_FAKE_OPENID
    now = datetime.now(UTC)
    # 2 小时前的成功会话：不在 1 小时窗口内，不计入
    create_stored(
        Session(
            sessionId="s-hour-old",
            ownerOpenid=openid,
            requestId="r-hour-old",
            topic="旧的",
            status="reported",
            createdAt=now - timedelta(hours=2),
            updatedAt=now - timedelta(hours=2),
        )
    )
    # 30 分钟前的失败会话：不计数
    create_stored(
        Session(
            sessionId="s-hour-failed",
            ownerOpenid=openid,
            requestId="r-hour-failed",
            topic="失败的",
            status="failed",
            createdAt=now - timedelta(minutes=30),
            updatedAt=now - timedelta(minutes=30),
        )
    )
    runner = FakeRunner()
    app.state.quiz_runner = runner
    resp = _start(client, headers, "req-hour-ok")
    assert resp.status_code == 200
    assert runner.calls == 1
    # 此刻窗口内已有 1 个成功生成 → 第 2 次被限流
    resp = _start(client, headers, "req-hour-blocked")
    assert resp.status_code == 429
    assert resp.json()["error"]["code"] == "RATE_LIMITED"


def test_daily_session_cap_is_global(client, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "DAILY_SESSION_CAP", 1)
    # 用户 A 生成 1 组（占满全局日上限）
    app.state.quiz_runner = FakeRunner()
    headers_a = _login(client)
    assert _start(client, headers_a, "req-cap-a").status_code == 200
    # 另一用户的会话也占用全局额度（dev fake openid 与 A 相同，直接造 other-openid 的会话）
    create_stored(
        Session(
            sessionId="s-cap-other",
            ownerOpenid="other-openid",
            requestId="r-cap-other",
            topic="别人的",
            status="reported",
            createdAt=datetime.now(UTC),
            updatedAt=datetime.now(UTC),
        )
    )
    resp = _start(client, headers_a, "req-cap-blocked")
    assert resp.status_code == 429
    assert resp.json()["error"]["code"] == "RATE_LIMITED"


def test_daily_cap_does_not_count_failed(client, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "DAILY_SESSION_CAP", 1)
    openid = s.DEV_FAKE_OPENID
    create_stored(
        Session(
            sessionId="s-cap-failed",
            ownerOpenid=openid,
            requestId="r-cap-failed",
            topic="失败的",
            status="failed",
            createdAt=datetime.now(UTC),
            updatedAt=datetime.now(UTC),
        )
    )
    runner = FakeRunner()
    app.state.quiz_runner = runner
    headers = _login(client)
    assert _start(client, headers, "req-cap-ok").status_code == 200
    assert runner.calls == 1


def test_quota_exceeded_takes_precedence_message(client, monkeypatch):
    """同时超每日 3 组业务额度与运维上限时，业务额度错误优先（保持原语义）。"""
    s = get_settings()
    monkeypatch.setattr(s, "DAILY_SESSION_CAP", 1)
    monkeypatch.setattr(s, "HOURLY_LIMIT_PER_OPENID", 1)
    headers = _login(client)
    openid = s.DEV_FAKE_OPENID
    now = datetime.now(UTC)
    # 已有 3 组今日成功会话（业务额度满）
    for i in range(3):
        create_stored(
            Session(
                sessionId=f"s-prio-{i}",
                ownerOpenid=openid,
                requestId=f"r-prio-{i}",
                topic="已用",
                status="reported",
                createdAt=now,
                updatedAt=now,
            )
        )
    resp = _start(client, headers, "req-prio")
    assert resp.status_code == 429
    assert resp.json()["error"]["code"] == "QUOTA_EXCEEDED"
