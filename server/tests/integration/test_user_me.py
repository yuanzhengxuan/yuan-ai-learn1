"""S3 用户信息接口集成测试：登录 upsert 用户 + GET /users/me（MySQL 测试库）。"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import get_settings
from app.db.models import User
from app.main import app
from app.schemas.llm import LLMOption, LLMQuestion, QuizLLMOutput
from tests.helpers import get_stored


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


class ReportRunner:
    def __call__(self, payload):
        return {"raw": FakeRaw(), "parsed": None, "parsing_error": ValueError("fallback")}


def _user_count(openid: str) -> int:
    async def run():
        engine = create_async_engine(get_settings().TEST_DATABASE_URL)
        maker = async_sessionmaker(engine, expire_on_commit=False)
        try:
            async with maker() as db:
                return (await db.execute(select(func.count()).select_from(User).where(User.openid == openid))).scalar()
        finally:
            await engine.dispose()

    import asyncio

    return asyncio.run(run())


def test_login_upserts_user_and_returns_profile(client):
    openid = get_settings().DEV_FAKE_OPENID
    first = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]
    second = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]
    assert first["user"]["userId"]
    assert first["user"]["nickname"] == "微信用户"
    assert first["user"]["avatarUrl"] == ""
    assert first["user"]["userId"] == second["user"]["userId"]
    assert _user_count(openid) == 1


def test_users_me_new_user_defaults(client):
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    headers = {"Authorization": f"Bearer {token}"}
    resp = client.get("/api/v1/users/me", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["user"]["nickname"] == "微信用户"
    assert data["stats"] == {"totalSessions": 0, "totalAnswers": 0, "correctRate": 0, "wrongCount": 0}
    assert data["quota"]["limit"] == 3
    assert data["quota"]["used"] == 0
    assert data["quota"]["remaining"] == 3
    assert data["quota"]["resetAt"].endswith("Z")


def test_users_me_requires_token(client):
    resp = client.get("/api/v1/users/me")
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "UNAUTHORIZED"


def test_users_me_after_quiz_and_report(client):
    app.state.quiz_runner = QuizRunner()
    app.state.report_runner = ReportRunner()
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    headers = {"Authorization": f"Bearer {token}"}
    start = client.post(
        "/api/v1/quiz/start",
        json={"requestId": "req-me-1", "topic": "TCP 三次握手", "difficulty": "medium", "count": 5},
        headers=headers,
    ).json()["data"]
    sid = start["sessionId"]

    # 生成 1 组后：额度已用 1；尚未答完/报告 → totalSessions 仍 0
    me = client.get("/api/v1/users/me", headers=headers).json()["data"]
    assert me["quota"]["used"] == 1 and me["quota"]["remaining"] == 2
    assert me["stats"]["totalSessions"] == 0

    stored = get_stored(sid)
    for i, q in enumerate(stored.questions):
        key = q.answerKey if i != 0 else next(o.key for o in q.options if o.key != q.answerKey)
        client.post(
            f"/api/v1/quiz/{sid}/answer",
            json={"questionId": q.id, "selectedKey": key, "elapsedMs": 1000},
            headers=headers,
        )
    client.post(f"/api/v1/quiz/{sid}/report", json={}, headers=headers)

    me = client.get("/api/v1/users/me", headers=headers).json()["data"]
    assert me["stats"]["totalSessions"] == 1
    assert me["stats"]["totalAnswers"] == 5
    assert me["stats"]["correctRate"] == 80
    assert me["stats"]["wrongCount"] == 1
    assert me["quota"]["used"] == 1
