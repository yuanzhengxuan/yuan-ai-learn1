"""登录与会话鉴权集成测试（TestClient + 临时目录 store）。"""

from datetime import UTC, datetime

from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.schemas.session import Session
from app.storage.json_file import JsonFileSessionStore


def _client(tmp_path):
    client = TestClient(app)
    client.__enter__()
    app.state.store = JsonFileSessionStore(tmp_path)
    return client


def test_wx_login_dev_fake_openid(tmp_path):
    client = _client(tmp_path)
    try:
        resp = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["ok"] is True
        assert body["data"]["token"]
        assert body["data"]["expiresIn"] > 0
    finally:
        client.__exit__(None, None, None)


def test_wx_login_empty_code_invalid_input(tmp_path):
    client = _client(tmp_path)
    try:
        resp = client.post("/api/v1/auth/wx-login", json={"code": ""})
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_INPUT"
    finally:
        client.__exit__(None, None, None)


def test_session_requires_token(tmp_path):
    client = _client(tmp_path)
    try:
        resp = client.get("/api/v1/sessions/abc")
        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "UNAUTHORIZED"
    finally:
        client.__exit__(None, None, None)


def test_session_not_found_and_forbidden(tmp_path):
    client = _client(tmp_path)
    try:
        token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
        headers = {"Authorization": f"Bearer {token}"}

        resp = client.get("/api/v1/sessions/missing", headers=headers)
        assert resp.status_code == 404
        assert resp.json()["error"]["code"] == "NOT_FOUND"

        now = datetime.now(UTC)
        other = Session(
            sessionId="s-other",
            ownerOpenid="someone-else",
            requestId="r1",
            topic="TCP 三次握手",
            createdAt=now,
            updatedAt=now,
        )
        app.state.store = JsonFileSessionStore(tmp_path)
        import asyncio

        asyncio.run(app.state.store.create(other))

        resp = client.get("/api/v1/sessions/s-other", headers=headers)
        assert resp.status_code == 403
        assert resp.json()["error"]["code"] == "FORBIDDEN"
    finally:
        client.__exit__(None, None, None)


def test_session_owner_ok_and_no_answer_leak(tmp_path):
    from app.schemas.session import Option, Question

    client = _client(tmp_path)
    try:
        token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
        headers = {"Authorization": f"Bearer {token}"}
        openid = get_settings().DEV_FAKE_OPENID
        now = datetime.now(UTC)
        s = Session(
            sessionId="s1",
            ownerOpenid=openid,
            requestId="r1",
            topic="TCP 三次握手",
            status="ready",
            actualCount=1,
            questions=[
                Question(
                    id="q1",
                    index=0,
                    type="single",
                    stem="题干",
                    options=[Option(key="A", text="甲"), Option(key="B", text="乙")],
                    answerKey="B",
                    explanation="解析",
                    knowledgePoint="知识点",
                )
            ],
            createdAt=now,
            updatedAt=now,
        )
        import asyncio

        asyncio.run(app.state.store.create(s))
        resp = client.get("/api/v1/sessions/s1", headers=headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        q = data["questions"][0]
        assert "answerKey" not in q
        assert "explanation" not in q
        assert "knowledgePoint" not in q
    finally:
        client.__exit__(None, None, None)
