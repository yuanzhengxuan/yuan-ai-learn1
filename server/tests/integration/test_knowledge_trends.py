"""学习分析：按知识点聚合最近练习的正确率趋势。"""

from datetime import UTC, datetime, timedelta

from app.config import get_settings
from tests.helpers import create_stored, make_reported_session


def _headers(client) -> dict[str, str]:
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    return {"Authorization": f"Bearer {token}"}


def test_knowledge_trends_use_reported_sessions_for_weak_points(client):
    openid = get_settings().DEV_FAKE_OPENID
    now = datetime.now(UTC)
    create_stored(
        make_reported_session(
            sid="s-kp-1", openid=openid, request_id="r-kp-1", finished_at=now - timedelta(hours=3),
            total=4, correct_count=2, question_kps=("暗反应",) * 4,
        )
    )
    create_stored(
        make_reported_session(
            sid="s-kp-2", openid=openid, request_id="r-kp-2", finished_at=now - timedelta(hours=2),
            total=4, correct_count=3, question_kps=("暗反应",) * 4,
        )
    )
    create_stored(
        make_reported_session(
            sid="s-kp-3", openid=openid, request_id="r-kp-3", finished_at=now - timedelta(hours=1),
            total=4, correct_count=4, question_kps=("暗反应",) * 4,
        )
    )
    create_stored(
        make_reported_session(
            sid="s-kp-4", openid=openid, request_id="r-kp-4", finished_at=now - timedelta(minutes=30),
            total=4, correct_count=2, question_kps=("光合作用",) * 4,
        )
    )
    create_stored(
        make_reported_session(
            sid="s-kp-deleted", openid=openid, request_id="r-kp-deleted", finished_at=now - timedelta(minutes=5),
            total=4, correct_count=1, question_kps=("暗反应",) * 4,
        )
    )
    create_stored(
        make_reported_session(
            sid="s-kp-extra", openid=openid, request_id="r-kp-extra", finished_at=now - timedelta(minutes=10),
            total=4, correct_count=4, question_kps=("拓展知识点",) * 4,
        )
    )
    headers = _headers(client)
    assert client.delete("/api/v1/sessions/s-kp-deleted", headers=headers).status_code == 200

    resp = client.get("/api/v1/users/me/stats", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert [w["knowledgePoint"] for w in data["weakPoints"]] == ["暗反应", "光合作用"]
    trends = {item["knowledgePoint"]: item["points"] for item in data["knowledgeTrends"]}
    assert [(p["sessionId"], p["scorePct"]) for p in trends["暗反应"]] == [
        ("s-kp-1", 50),
        ("s-kp-2", 75),
        ("s-kp-3", 100),
    ]
    assert [(p["sessionId"], p["scorePct"]) for p in trends["光合作用"]] == [("s-kp-4", 50)]
    assert [(p["sessionId"], p["scorePct"]) for p in trends["拓展知识点"]] == [("s-kp-extra", 100)]
    assert [item["knowledgePoint"] for item in data["knowledgeTrends"]] == ["暗反应", "光合作用", "拓展知识点"]
    assert all("finishedAt" in point for item in data["knowledgeTrends"] for point in item["points"])


def test_knowledge_trends_keep_latest_eight_sessions_per_kp(client):
    openid = get_settings().DEV_FAKE_OPENID
    now = datetime.now(UTC)
    for i in range(1, 10):
        create_stored(
            make_reported_session(
                sid=f"s-limit-{i}", openid=openid, request_id=f"r-limit-{i}",
                finished_at=now - timedelta(hours=10 - i),
                total=2, correct_count=1, question_kps=("限制点", "限制点"),
            )
        )
    headers = _headers(client)
    data = client.get("/api/v1/users/me/stats", headers=headers).json()["data"]
    points = next(item["points"] for item in data["knowledgeTrends"] if item["knowledgePoint"] == "限制点")
    assert [p["sessionId"] for p in points] == [f"s-limit-{i}" for i in range(2, 10)]
    assert all(p["scorePct"] == 50 for p in points)
