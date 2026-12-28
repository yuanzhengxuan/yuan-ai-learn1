"""D5 恢复与异常用例集成测试（断点恢复 / 过期 token / 登录失败 / code2session）。"""

import json
from datetime import UTC, datetime, timedelta

import jwt
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.schemas.llm import LLMOption, LLMQuestion, QuizLLMOutput
from app.storage.json_file import JsonFileSessionStore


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


class QuizRunner:
    def __call__(self, payload):
        return {
            "raw": FakeRaw(),
            "parsed": QuizLLMOutput(questions=[_llm_q(i) for i in range(1, 6)]),
            "parsing_error": None,
        }


def _setup(tmp_path):
    client = TestClient(app)
    client.__enter__()
    app.state.store = JsonFileSessionStore(tmp_path)
    app.state.quiz_runner = QuizRunner()
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    headers = {"Authorization": f"Bearer {token}"}
    start = client.post(
        "/api/v1/quiz/start",
        json={"requestId": "req-1", "topic": "TCP 三次握手", "difficulty": "medium", "count": 5},
        headers=headers,
    ).json()["data"]
    return client, headers, start["sessionId"]


def test_resume_after_two_answers(tmp_path):
    """TC-08：答 2 题后恢复，已答锁定、未答不下发解析。"""
    client, headers, sid = _setup(tmp_path)
    try:
        stored = json.loads((tmp_path / "sessions" / f"{sid}.json").read_text(encoding="utf-8"))
        qs = stored["questions"]
        for i in range(2):
            resp = client.post(
                f"/api/v1/quiz/{sid}/answer",
                json={"questionId": qs[i]["id"], "selectedKey": qs[i]["answerKey"], "elapsedMs": 1000},
                headers=headers,
            )
            assert resp.status_code == 200

        data = client.get(f"/api/v1/sessions/{sid}", headers=headers).json()["data"]
        assert data["status"] == "ready"
        assert len(data["answers"]) == 2
        for i in range(2):
            q = data["questions"][i]
            assert q["correct"] is True
            assert q["selectedKey"] == qs[i]["answerKey"]
            assert q["explanation"]
        for i in range(2, 5):
            q = data["questions"][i]
            assert "explanation" not in q
            assert "correctKey" not in q
    finally:
        client.__exit__(None, None, None)


def test_expired_token_returns_unauthorized(tmp_path):
    """TC-19：过期 token → 401 UNAUTHORIZED。"""
    client, _, sid = _setup(tmp_path)
    try:
        s = get_settings()
        expired = jwt.encode(
            {"sub": s.DEV_FAKE_OPENID, "iat": int((datetime.now(UTC) - timedelta(hours=3)).timestamp()),
             "exp": int((datetime.now(UTC) - timedelta(hours=1)).timestamp())},
            s.JWT_SECRET,
            algorithm="HS256",
        )
        resp = client.get(f"/api/v1/sessions/{sid}", headers={"Authorization": f"Bearer {expired}"})
        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "UNAUTHORIZED"
    finally:
        client.__exit__(None, None, None)


def test_login_failed_when_wx_not_configured_in_prod(tmp_path, monkeypatch):
    """TC-20：prod 未配置微信参数 → LOGIN_FAILED 401。"""
    s = get_settings()
    monkeypatch.setattr(s, "ENV", "prod")
    monkeypatch.setattr(s, "DEV_FAKE_OPENID", "")
    monkeypatch.setattr(s, "WX_APPID", "")
    monkeypatch.setattr(s, "WX_APPSECRET", "")
    client = TestClient(app)
    client.__enter__()
    try:
        resp = client.post("/api/v1/auth/wx-login", json={"code": "any-code"})
        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "LOGIN_FAILED"
    finally:
        client.__exit__(None, None, None)


class _FakeResp:
    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload


def _fake_async_client(payload):
    class FakeClient:
        def __init__(self, *a, **kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def get(self, *a, **kw):
            return _FakeResp(payload)

    return FakeClient


def test_code2session_success(tmp_path, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "ENV", "prod")
    monkeypatch.setattr(s, "DEV_FAKE_OPENID", "")
    monkeypatch.setattr(s, "WX_APPID", "wx-appid")
    monkeypatch.setattr(s, "WX_APPSECRET", "wx-secret")

    from app.services import auth_service

    monkeypatch.setattr(auth_service.httpx, "AsyncClient", _fake_async_client({"openid": "wx-openid-1"}))
    client = TestClient(app)
    client.__enter__()
    try:
        resp = client.post("/api/v1/auth/wx-login", json={"code": "valid-code"})
        assert resp.status_code == 200
        token = resp.json()["data"]["token"]
        assert auth_service.decode_token(token) == "wx-openid-1"
    finally:
        client.__exit__(None, None, None)


def test_code2session_failure_returns_login_failed(tmp_path, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "ENV", "prod")
    monkeypatch.setattr(s, "DEV_FAKE_OPENID", "")
    monkeypatch.setattr(s, "WX_APPID", "wx-appid")
    monkeypatch.setattr(s, "WX_APPSECRET", "wx-secret")

    from app.services import auth_service

    monkeypatch.setattr(
        auth_service.httpx, "AsyncClient", _fake_async_client({"errcode": 40029, "errmsg": "invalid code"})
    )
    client = TestClient(app)
    client.__enter__()
    try:
        resp = client.post("/api/v1/auth/wx-login", json={"code": "bad-code"})
        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "LOGIN_FAILED"
    finally:
        client.__exit__(None, None, None)
