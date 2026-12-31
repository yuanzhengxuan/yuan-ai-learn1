"""错题本管理：仅从错题本移除，学习分析不变；再次答错会重新出现。"""

from datetime import UTC, datetime, timedelta

from app.config import get_settings
from tests.helpers import create_stored, make_reported_session


def _headers(client) -> dict[str, str]:
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    return {"Authorization": f"Bearer {token}"}


def _reported(sid: str, finished_at: datetime, *, openid: str | None = None):
    return make_reported_session(
        sid=sid,
        openid=openid or get_settings().DEV_FAKE_OPENID,
        request_id="r-" + sid,
        finished_at=finished_at,
        topic="错题本管理测试",
        total=5,
        correct_count=3,
        wrong_kps=("暗反应", "光合作用"),
        stem_prefix="同题",
    )


def _all_items(data: dict) -> list[dict]:
    return [item for group in data["groups"] for item in group["items"]]


def test_remove_wrong_question_hides_card_but_keeps_analysis_and_records(client):
    now = datetime.now(UTC)
    create_stored(_reported("s-wb-remove", now - timedelta(minutes=2)))
    headers = _headers(client)
    before_wrong = client.get("/api/v1/wrong-questions", headers=headers).json()["data"]
    target = next(item for item in _all_items(before_wrong) if item["questionId"] == "q4")
    before_stats = client.get("/api/v1/users/me/stats", headers=headers).json()["data"]

    resp = client.post(
        "/api/v1/wrong-questions/remove",
        json={"items": [{"sessionId": target["sessionId"], "questionId": target["questionId"]}]},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["data"] == {"removed": 1}

    after_wrong = client.get("/api/v1/wrong-questions", headers=headers).json()["data"]
    assert after_wrong["totalWrong"] == 1
    assert all(item["questionId"] != "q4" for item in _all_items(after_wrong))
    assert client.get(
        f"/api/v1/wrong-questions/{target['sessionId']}/{target['questionId']}", headers=headers
    ).status_code == 404

    after_stats = client.get("/api/v1/users/me/stats", headers=headers).json()["data"]
    assert after_stats["stats"] == before_stats["stats"]
    assert after_stats["weakPoints"] == before_stats["weakPoints"]
    assert after_stats["trend"] == before_stats["trend"]
    assert after_stats["knowledgeTrends"] == before_stats["knowledgeTrends"]
    records = client.get("/api/v1/sessions", headers=headers).json()["data"]["items"]
    assert [item["sessionId"] for item in records] == ["s-wb-remove"]


def test_removed_wrong_question_reappears_after_new_wrong_answer(client):
    now = datetime.now(UTC)
    create_stored(_reported("s-wb-first", now - timedelta(minutes=2)))
    headers = _headers(client)
    target = next(item for item in _all_items(client.get("/api/v1/wrong-questions", headers=headers).json()["data"]) if item["questionId"] == "q4")
    remove = client.post(
        "/api/v1/wrong-questions/remove",
        json={"items": [{"sessionId": target["sessionId"], "questionId": target["questionId"]}]},
        headers=headers,
    )
    assert remove.status_code == 200 and remove.json()["data"] == {"removed": 1}
    create_stored(_reported("s-wb-again", now + timedelta(minutes=1)))
    wrong = client.get("/api/v1/wrong-questions", headers=headers).json()["data"]
    same_stem = next(item for item in _all_items(wrong) if item["stem"] == target["stem"])
    assert same_stem["wrongCount"] == 2
    assert same_stem["sessionId"] == "s-wb-again"


def test_remove_wrong_questions_ignores_unowned_or_invalid_refs_and_requires_auth(client):
    headers = _headers(client)
    create_stored(_reported("s-wb-foreign", datetime.now(UTC) - timedelta(minutes=2), openid="someone-else"))
    resp = client.post(
        "/api/v1/wrong-questions/remove",
        json={"items": [{"sessionId": "s-wb-foreign", "questionId": "q4"}]},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["data"] == {"removed": 0}
    assert client.post("/api/v1/wrong-questions/remove", json={"items": []}, headers=headers).status_code == 400
    assert client.post("/api/v1/wrong-questions/remove", json={"items": [{"sessionId": "x", "questionId": "q4"}]}).status_code == 401
