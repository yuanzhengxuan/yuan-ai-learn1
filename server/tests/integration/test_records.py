"""S4 学习记录列表接口集成测试：倒序 / 分页 / 仅 reported / 隔离。"""

from datetime import UTC, datetime, timedelta

from app.config import get_settings
from app.schemas.session import Session
from tests.helpers import create_stored, make_reported_session


def _login(client):
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    return {"Authorization": f"Bearer {token}"}


def _base_time():
    return datetime(2026, 12, 29, 6, 0, 0, tzinfo=UTC)


def test_records_requires_token(client):
    resp = client.get("/api/v1/sessions")
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "UNAUTHORIZED"


def test_records_empty(client):
    headers = _login(client)
    resp = client.get("/api/v1/sessions", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data == {"items": [], "nextCursor": None}


def test_records_desc_order_and_fields(client):
    headers = _login(client)
    openid = get_settings().DEV_FAKE_OPENID
    base = _base_time()
    # 造 3 条报告会话（时间递增）+ 1 条未完成会话 + 1 条 failed 会话
    for i in range(3):
        create_stored(
            make_reported_session(
                sid=f"s-rec-{i}",
                openid=openid,
                request_id=f"r-rec-{i}",
                finished_at=base + timedelta(minutes=i),
                topic=f"主题{i}",
                total=5,
                correct_count=2 + i,
                duration_ms=90000 + i,
            )
        )
    create_stored(
        Session(
            sessionId="s-ready",
            ownerOpenid=openid,
            requestId="r-ready",
            topic="未完成",
            status="ready",
            createdAt=base,
            updatedAt=base,
        )
    )
    create_stored(
        Session(
            sessionId="s-failed",
            ownerOpenid=openid,
            requestId="r-failed",
            topic="失败",
            status="failed",
            createdAt=base,
            updatedAt=base,
        )
    )

    data = client.get("/api/v1/sessions", headers=headers).json()["data"]
    items = data["items"]
    assert [it["sessionId"] for it in items] == ["s-rec-2", "s-rec-1", "s-rec-0"]
    assert data["nextCursor"] is None
    first = items[0]
    assert first["topic"] == "主题2"
    assert first["difficulty"] == "medium"
    assert first["total"] == 5
    assert first["correctCount"] == 4
    assert first["scorePct"] == 80
    assert first["durationMs"] == 90002
    assert first["finishedAt"] == "2026-12-29T06:02:00Z"


def test_records_pagination_no_duplicates(client):
    headers = _login(client)
    openid = get_settings().DEV_FAKE_OPENID
    base = _base_time()
    for i in range(25):
        create_stored(
            make_reported_session(
                sid=f"s-page-{i:02d}",
                openid=openid,
                request_id=f"r-page-{i:02d}",
                finished_at=base + timedelta(seconds=i),
            )
        )

    page1 = client.get("/api/v1/sessions?limit=20", headers=headers).json()["data"]
    assert len(page1["items"]) == 20
    assert page1["nextCursor"]
    assert page1["items"][0]["sessionId"] == "s-page-24"

    page2 = client.get(
        f"/api/v1/sessions?limit=20&cursor={page1['nextCursor']}", headers=headers
    ).json()["data"]
    assert len(page2["items"]) == 5
    assert page2["nextCursor"] is None
    ids = [it["sessionId"] for it in page1["items"] + page2["items"]]
    assert len(ids) == len(set(ids)) == 25
    assert ids[-1] == "s-page-00"


def test_records_invalid_cursor_returns_400(client):
    headers = _login(client)
    resp = client.get("/api/v1/sessions?cursor=bad-cursor!!", headers=headers)
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "INVALID_INPUT"


def test_records_isolated_between_users(client):
    headers = _login(client)
    base = _base_time()
    create_stored(
        make_reported_session(
            sid="s-other-user",
            openid="another-openid",
            request_id="r-other",
            finished_at=base,
        )
    )
    data = client.get("/api/v1/sessions", headers=headers).json()["data"]
    assert data["items"] == []
