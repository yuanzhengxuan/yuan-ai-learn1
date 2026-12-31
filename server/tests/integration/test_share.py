"""S7 分享报告集成测试：创建快照（幂等/权限）/ 公开摘要（脱敏）/ 好友开同主题新题。"""

import json
from datetime import UTC, datetime

from app.config import get_settings
from app.main import app
from app.schemas.llm import LLMOption, LLMQuestion, QuizLLMOutput
from app.schemas.session import Session
from app.services.auth_service import create_token
from tests.helpers import create_stored, make_reported_session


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
    def __init__(self):
        self.calls = []

    def __call__(self, payload):
        self.calls.append(payload)
        return {
            "raw": FakeRaw(),
            "parsed": QuizLLMOutput(questions=[_llm_q(i) for i in range(1, 6)]),
            "parsing_error": None,
        }


def _login(client):
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    return {"Authorization": f"Bearer {token}"}, token


def _base_time():
    return datetime(2026, 12, 29, 6, 0, 0, tzinfo=UTC)


def test_share_requires_token_and_owner(client):
    headers, _ = _login(client)
    base = _base_time()
    create_stored(
        make_reported_session(
            sid="s-share-1",
            openid="someone-else",
            request_id="r-share-1",
            finished_at=base,
            topic="TCP 三次握手",
            total=5,
            correct_count=4,
        )
    )
    assert client.post("/api/v1/sessions/missing/share", headers=headers).status_code == 404
    assert client.post("/api/v1/sessions/s-share-1/share", headers=headers).status_code == 403
    assert client.post("/api/v1/sessions/s-share-1/share").status_code == 401


def test_share_incomplete_when_not_reported(client):
    headers, _ = _login(client)
    create_stored(
        Session(
            sessionId="s-unfinished",
            ownerOpenid=get_settings().DEV_FAKE_OPENID,
            requestId="r-unfinished",
            topic="未完成",
            status="ready",
            createdAt=_base_time(),
            updatedAt=_base_time(),
        )
    )
    resp = client.post("/api/v1/sessions/s-unfinished/share", headers=headers)
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "INCOMPLETE"


def test_share_create_idempotent_and_public_payload_sanitized(client):
    headers, _ = _login(client)
    base = _base_time()
    create_stored(
        make_reported_session(
            sid="s-share-ok",
            openid=get_settings().DEV_FAKE_OPENID,
            request_id="r-share-ok",
            finished_at=base,
            topic="TCP 三次握手",
            difficulty="medium",
            total=5,
            correct_count=4,
            duration_ms=93000,
        )
    )
    first = client.post("/api/v1/sessions/s-share-ok/share", headers=headers)
    assert first.status_code == 200
    share_id = first.json()["data"]["shareId"]
    assert len(share_id) == 32
    second = client.post("/api/v1/sessions/s-share-ok/share", headers=headers)
    assert second.json()["data"]["shareId"] == share_id

    # 公开访问（无 token）
    resp = client.get(f"/api/v1/share/{share_id}")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data == {
        "shareId": share_id,
        "nickname": "微信用户",
        "topic": "TCP 三次握手",
        "difficulty": "medium",
        "total": 5,
        "correctCount": 4,
        "scorePct": 80,
        "durationMs": 93000,
        "finishedAt": "2026-12-29T06:00:00Z",
        "summary": ["要点一", "要点二"],
        "summarySource": "fallback",
    }
    raw = json.dumps(resp.json(), ensure_ascii=False)
    for forbidden in ("openid", "userId", "user_id", "answerKey", "explanation", "selectedKey", "details"):
        assert forbidden not in raw


def test_share_missing_returns_404(client):
    resp = client.get("/api/v1/share/not-exist-share-id")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NOT_FOUND"


def test_friend_starts_same_topic_and_uses_own_quota(client):
    headers, _ = _login(client)
    base = _base_time()
    create_stored(
        make_reported_session(
            sid="s-share-friend",
            openid=get_settings().DEV_FAKE_OPENID,
            request_id="r-share-friend",
            finished_at=base,
            topic="TCP 三次握手",
            difficulty="hard",
            total=10,
            correct_count=8,
        )
    )
    share_id = client.post("/api/v1/sessions/s-share-friend/share", headers=headers).json()["data"]["shareId"]
    snapshot = client.get(f"/api/v1/share/{share_id}").json()["data"]
    assert snapshot["total"] == 10 and snapshot["difficulty"] == "hard"

    # 好友（另一个 openid）用自己的 token 开同主题新题
    owner_before = client.get("/api/v1/users/me", headers=headers).json()["data"]
    friend_token, _ = create_token("friend-openid")
    friend_headers = {"Authorization": f"Bearer {friend_token}"}
    app.state.quiz_runner = QuizRunner()
    resp = client.post(
        "/api/v1/quiz/start",
        json={
            "requestId": "req-friend-1",
            "topic": snapshot["topic"],
            "difficulty": snapshot["difficulty"],
            "count": snapshot["total"],
        },
        headers=friend_headers,
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["total"] == 10
    assert data["quota"]["used"] == 1
    # 好友额度独立，不影响分享者
    owner_after = client.get("/api/v1/users/me", headers=headers).json()["data"]
    assert owner_after["quota"] == owner_before["quota"]
