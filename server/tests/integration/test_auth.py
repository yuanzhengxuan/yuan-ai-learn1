"""登录与会话鉴权集成测试（TestClient + MySQL 测试库）。"""

from datetime import UTC, datetime

from app.config import get_settings
from app.schemas.session import Session
from tests.helpers import create_stored


def test_wx_login_dev_fake_openid(client):
    resp = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["ok"] is True
    assert body["data"]["token"]
    assert body["data"]["expiresIn"] > 0


def test_wx_login_empty_code_invalid_input(client):
    resp = client.post("/api/v1/auth/wx-login", json={"code": ""})
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "INVALID_INPUT"


def test_session_requires_token(client):
    resp = client.get("/api/v1/sessions/abc")
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "UNAUTHORIZED"


def test_session_not_found_and_forbidden(client):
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
    create_stored(other)

    resp = client.get("/api/v1/sessions/s-other", headers=headers)
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "FORBIDDEN"


def test_session_owner_ok_and_no_answer_leak(client):
    from app.schemas.session import Option, Question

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
    create_stored(s)
    resp = client.get("/api/v1/sessions/s1", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    q = data["questions"][0]
    assert "answerKey" not in q
    assert "explanation" not in q
    assert "knowledgePoint" not in q


