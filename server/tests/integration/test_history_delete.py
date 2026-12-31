"""学习记录软删除：隐藏记录/统计/错题/分享，但不返还当日额度。"""

from datetime import UTC, datetime, timedelta

from app.config import get_settings
from tests.helpers import create_stored, make_reported_session


def _headers(client) -> dict[str, str]:
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    return {"Authorization": f"Bearer {token}"}


def _seed_two_sessions():
    openid = get_settings().DEV_FAKE_OPENID
    now = datetime.now(UTC)
    keep = make_reported_session(
        sid="s-keep",
        openid=openid,
        request_id="r-keep",
        finished_at=now - timedelta(minutes=3),
        topic="TCP 三次握手",
        correct_count=5,
        wrong_kps=(),
    )
    delete = make_reported_session(
        sid="s-delete",
        openid=openid,
        request_id="r-delete",
        finished_at=now - timedelta(minutes=1),
        topic="毛泽东思想",
        correct_count=4,
        wrong_kps=("暗反应",),
    )
    create_stored(keep)
    create_stored(delete)
    return openid, keep, delete


def test_delete_reported_session_hides_everything_but_keeps_quota(client):
    openid, keep, delete = _seed_two_sessions()
    headers = _headers(client)
    share_id = client.post("/api/v1/sessions/s-delete/share", headers=headers).json()["data"]["shareId"]

    before_me = client.get("/api/v1/users/me", headers=headers).json()["data"]
    assert before_me["quota"]["used"] >= 1
    before_used = before_me["quota"]["used"]
    before_stats = before_me["stats"]
    assert before_stats["totalSessions"] == 2
    assert before_stats["totalAnswers"] == 10
    assert before_stats["wrongCount"] == 1

    resp = client.delete("/api/v1/sessions/s-delete", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["data"] == {"deleted": True}

    after_me = client.get("/api/v1/users/me", headers=headers).json()["data"]
    assert after_me["quota"]["used"] == before_used
    assert after_me["stats"] == {
        "totalSessions": 1,
        "totalAnswers": 5,
        "correctRate": 100,
        "wrongCount": 0,
    }

    records = client.get("/api/v1/sessions", headers=headers).json()["data"]
    assert [item["sessionId"] for item in records["items"]] == [keep.sessionId]

    stats = client.get("/api/v1/users/me/stats", headers=headers).json()["data"]
    assert stats["weakPoints"] == []
    assert [point["sessionId"] for point in stats["trend"]] == [keep.sessionId]

    wrong = client.get("/api/v1/wrong-questions", headers=headers).json()["data"]
    assert wrong["totalWrong"] == 0 and wrong["groups"] == []

    assert client.get("/api/v1/sessions/s-delete", headers=headers).status_code == 404
    assert client.get(f"/api/v1/share/{share_id}").status_code == 404
    assert client.delete("/api/v1/sessions/s-delete", headers=headers).status_code == 404


def test_delete_requires_owner_and_existing_reported_session(client):
    openid, _, _ = _seed_two_sessions()
    headers = _headers(client)
    other = make_reported_session(
        sid="s-other",
        openid="someone-else",
        request_id="r-other",
        finished_at=datetime.now(UTC),
        correct_count=5,
        wrong_kps=(),
    )
    create_stored(other)
    assert client.delete("/api/v1/sessions/s-other", headers=headers).status_code == 403

    pending = make_reported_session(
        sid="s-pending",
        openid=openid,
        request_id="r-pending",
        finished_at=datetime.now(UTC),
        correct_count=5,
        wrong_kps=(),
    )
    pending.status = "ready"
    pending.report = None
    create_stored(pending)
    assert client.delete("/api/v1/sessions/s-pending", headers=headers).status_code == 404
    assert client.get("/api/v1/sessions/s-pending", headers=headers).status_code == 200


def test_delete_requires_auth(client):
    assert client.delete("/api/v1/sessions/whatever").status_code == 401


def test_soft_delete_releases_original_request_id_without_synthetic_collision(client):
    openid = get_settings().DEV_FAKE_OPENID
    now = datetime.now(UTC)
    first = make_reported_session(
        sid="s-release-a",
        openid=openid,
        request_id="req-release-original",
        finished_at=now - timedelta(minutes=3),
        correct_count=5,
        wrong_kps=(),
    )
    second = make_reported_session(
        sid="s-release-b",
        openid=openid,
        request_id=f"del-{first.sessionId}",
        finished_at=now - timedelta(minutes=2),
        correct_count=5,
        wrong_kps=(),
    )
    create_stored(first)
    create_stored(second)
    headers = _headers(client)
    assert client.delete(f"/api/v1/sessions/{first.sessionId}", headers=headers).status_code == 200
    third = make_reported_session(
        sid="s-release-c",
        openid=openid,
        request_id="req-release-original",
        finished_at=now - timedelta(minutes=1),
        correct_count=5,
        wrong_kps=(),
    )
    create_stored(third)
    assert client.get(f"/api/v1/sessions/{third.sessionId}", headers=headers).status_code == 200
