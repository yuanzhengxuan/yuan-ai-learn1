"""S4 学习分析接口集成测试：GET /users/me/stats（KPI / 最近 8 次趋势 / 薄弱点 TOP5）。"""

from datetime import UTC, datetime, timedelta

from app.config import get_settings
from tests.helpers import create_stored, make_reported_session


def _login(client):
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    return {"Authorization": f"Bearer {token}"}


def _base_time():
    return datetime(2026, 12, 29, 6, 0, 0, tzinfo=UTC)


def test_stats_requires_token(client):
    resp = client.get("/api/v1/users/me/stats")
    assert resp.status_code == 401


def test_stats_empty(client):
    headers = _login(client)
    data = client.get("/api/v1/users/me/stats", headers=headers).json()["data"]
    assert data["stats"] == {"totalSessions": 0, "totalAnswers": 0, "correctRate": 0, "wrongCount": 0}
    assert data["trend"] == []
    assert data["weakPoints"] == []


def test_stats_trend_last_8_ascending_and_weak_points_top5(client):
    headers = _login(client)
    openid = get_settings().DEV_FAKE_OPENID
    base = _base_time()
    # 10 次闯关，每次 5 题；前 5 次答错知识点 A/B/C 等，累计计数便于验证 TOP5
    for i in range(10):
        wrong_kps = ("学习动机理论", "审计证据", "资料分析速算", "握手状态迁移", "暗反应")
        correct_count = 5 - (i % 3)  # 5,4,3,5,4,3...
        create_stored(
            make_reported_session(
                sid=f"s-st-{i}",
                openid=openid,
                request_id=f"r-st-{i}",
                finished_at=base + timedelta(minutes=i),
                total=5,
                correct_count=correct_count,
                wrong_kps=wrong_kps,
            )
        )

    data = client.get("/api/v1/users/me/stats", headers=headers).json()["data"]
    trend = data["trend"]
    assert len(trend) == 8
    # 最近 8 次：s-st-2 .. s-st-9，时间升序
    assert [t["sessionId"] for t in trend] == [f"s-st-{i}" for i in range(2, 10)]
    assert trend[-1]["sessionId"] == "s-st-9"
    assert trend[-1]["finishedAt"] == "2026-12-29T06:09:00Z"
    assert trend[-1]["scorePct"] == 100
    # 薄弱点：按错题数降序（学习动机理论 6 次、审计证据 3 次）
    wps = data["weakPoints"]
    assert wps == [
        {"knowledgePoint": "学习动机理论", "wrongCount": 6},
        {"knowledgePoint": "审计证据", "wrongCount": 3},
    ]
    # 统计概览：10 次闯关、50 题、答对 41 题（82%）、错题去重后 2 道题干
    assert data["stats"]["totalSessions"] == 10
    assert data["stats"]["totalAnswers"] == 50
    assert data["stats"]["correctRate"] == 82
    assert data["stats"]["wrongCount"] == 2


def test_stats_isolated_between_users(client):
    headers = _login(client)
    base = _base_time()
    create_stored(
        make_reported_session(
            sid="s-other-st",
            openid="another-openid",
            request_id="r-other-st",
            finished_at=base,
            correct_count=5,
        )
    )
    data = client.get("/api/v1/users/me/stats", headers=headers).json()["data"]
    assert data["stats"]["totalSessions"] == 0
    assert data["trend"] == []
    assert data["weakPoints"] == []
