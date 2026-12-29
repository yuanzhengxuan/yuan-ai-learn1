"""S5 错题本接口集成测试：自动收录 / 按主题分组 / 跨会话合并 / 详情 / 越权。"""

from datetime import UTC, datetime, timedelta

from app.config import get_settings
from tests.helpers import create_stored, make_reported_session


def _login(client):
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    return {"Authorization": f"Bearer {token}"}


def _base_time():
    return datetime(2026, 12, 29, 6, 0, 0, tzinfo=UTC)


def test_wrong_questions_requires_token(client):
    assert client.get("/api/v1/wrong-questions").status_code == 401
    assert client.get("/api/v1/wrong-questions/s1/q1").status_code == 401


def test_wrong_questions_empty(client):
    headers = _login(client)
    data = client.get("/api/v1/wrong-questions", headers=headers).json()["data"]
    assert data == {"totalWrong": 0, "topicCount": 0, "groups": []}


def test_wrong_questions_grouped_by_topic(client):
    headers = _login(client)
    openid = get_settings().DEV_FAKE_OPENID
    base = _base_time()
    create_stored(
        make_reported_session(
            sid="s-w1",
            openid=openid,
            request_id="r-w1",
            finished_at=base,
            topic="教资 · 学习动机理论",
            total=5,
            correct_count=3,
            wrong_kps=("学习动机分类", "动机与效率"),
            stem_prefix="教资",
        )
    )
    create_stored(
        make_reported_session(
            sid="s-w2",
            openid=openid,
            request_id="r-w2",
            finished_at=base + timedelta(minutes=10),
            topic="CPA · 审计证据",
            total=5,
            correct_count=4,
            wrong_kps=("审计证据证明力",),
            stem_prefix="CPA",
        )
    )

    data = client.get("/api/v1/wrong-questions", headers=headers).json()["data"]
    assert data["totalWrong"] == 3
    assert data["topicCount"] == 2
    # 最近答错的主题在前
    assert [g["topic"] for g in data["groups"]] == ["CPA · 审计证据", "教资 · 学习动机理论"]
    g0 = data["groups"][0]
    assert g0["count"] == 1
    item = g0["items"][0]
    assert item["sessionId"] == "s-w2"
    assert item["correctKey"] == "A"
    assert item["correctText"].startswith("选项甲")
    assert item["selectedKey"] == "B"
    assert item["knowledgePoint"] == "审计证据证明力"
    assert item["wrongCount"] == 1
    assert item["answeredAt"] == "2026-12-29T06:10:00Z"
    g1 = data["groups"][1]
    assert g1["count"] == 2


def test_same_stem_across_sessions_merged_with_wrong_count(client):
    headers = _login(client)
    openid = get_settings().DEV_FAKE_OPENID
    base = _base_time()
    # 两次会话都错同一题干（q5），应合并为一条且 wrongCount = 2
    create_stored(
        make_reported_session(
            sid="s-merge-1",
            openid=openid,
            request_id="r-merge-1",
            finished_at=base,
            topic="TCP 三次握手",
            total=5,
            correct_count=4,
            wrong_kps=("握手状态迁移",),
        )
    )
    create_stored(
        make_reported_session(
            sid="s-merge-2",
            openid=openid,
            request_id="r-merge-2",
            finished_at=base + timedelta(minutes=5),
            topic="TCP 三次握手",
            total=5,
            correct_count=4,
            wrong_kps=("握手状态迁移",),
        )
    )
    data = client.get("/api/v1/wrong-questions", headers=headers).json()["data"]
    assert data["totalWrong"] == 1
    assert data["topicCount"] == 1
    item = data["groups"][0]["items"][0]
    assert item["wrongCount"] == 2
    # 取最近一次答错记录
    assert item["sessionId"] == "s-merge-2"
    assert item["answeredAt"] == "2026-12-29T06:05:00Z"


def test_wrong_detail_and_not_wrong(client):
    headers = _login(client)
    openid = get_settings().DEV_FAKE_OPENID
    base = _base_time()
    create_stored(
        make_reported_session(
            sid="s-detail",
            openid=openid,
            request_id="r-detail",
            finished_at=base,
            topic="教资 · 学习动机理论",
            total=5,
            correct_count=4,
            wrong_kps=("学习动机分类",),
        )
    )
    # q5 答错（correct_count=4 → 第 5 题错）
    resp = client.get("/api/v1/wrong-questions/s-detail/q5", headers=headers)
    assert resp.status_code == 200
    d = resp.json()["data"]
    assert d["sessionId"] == "s-detail"
    assert d["questionId"] == "q5"
    assert d["topic"] == "教资 · 学习动机理论"
    assert d["type"] == "single"
    assert len(d["options"]) == 4
    assert d["selectedKey"] == "B"
    assert d["correctKey"] == "A"
    assert d["correct"] is False
    assert d["explanation"]
    assert d["knowledgePoint"] == "学习动机分类"
    assert d["wrongCount"] == 1
    assert d["answeredAt"] == "2026-12-29T06:00:00Z"

    # q1 答对 → 不在错题本
    resp = client.get("/api/v1/wrong-questions/s-detail/q1", headers=headers)
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NOT_FOUND"


def test_wrong_detail_forbidden_and_missing(client):
    headers = _login(client)
    base = _base_time()
    create_stored(
        make_reported_session(
            sid="s-other-wrong",
            openid="another-openid",
            request_id="r-other-wrong",
            finished_at=base,
            total=5,
            correct_count=4,
        )
    )
    resp = client.get("/api/v1/wrong-questions/s-other-wrong/q5", headers=headers)
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "FORBIDDEN"

    resp = client.get("/api/v1/wrong-questions/missing/q1", headers=headers)
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NOT_FOUND"


def test_wrong_questions_isolated_between_users(client):
    headers = _login(client)
    base = _base_time()
    create_stored(
        make_reported_session(
            sid="s-other-w",
            openid="another-openid",
            request_id="r-other-w",
            finished_at=base,
            total=5,
            correct_count=3,
        )
    )
    data = client.get("/api/v1/wrong-questions", headers=headers).json()["data"]
    assert data["totalWrong"] == 0
    assert data["groups"] == []
