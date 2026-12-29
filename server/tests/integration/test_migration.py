"""S8 迁移脚本测试：JSON → MySQL（幂等 / dry-run / 计数校验）。"""

import asyncio
import json
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import get_settings
from app.db.models import AiCallLogModel, AnswerModel, QuestionModel, ReportModel, SessionModel, User
from app.schemas.session import AiCallLog, Session, Usage
from scripts.migrate_json_to_mysql import migrate
from tests.helpers import make_reported_session


def _write_fixture(tmp_path):
    data_dir = tmp_path / "data"
    sessions_dir = data_dir / "sessions"
    sessions_dir.mkdir(parents=True)
    ts = datetime(2026, 12, 20, 8, 0, 0, tzinfo=UTC)
    reported = make_reported_session(
        sid="s-json-1",
        openid="json-openid-1",
        request_id="r-json-1",
        finished_at=ts,
        total=5,
        correct_count=3,
    )
    (sessions_dir / "s-json-1.json").write_text(reported.model_dump_json(), encoding="utf-8")
    ready = Session(
        sessionId="s-json-2",
        ownerOpenid="json-openid-1",
        requestId="r-json-2",
        topic="光合作用",
        difficulty="easy",
        requestedCount=5,
        actualCount=1,
        status="ready",
        createdAt=ts,
        updatedAt=ts,
    )
    (sessions_dir / "s-json-2.json").write_text(ready.model_dump_json(), encoding="utf-8")
    log = AiCallLog(
        sessionId="s-json-1",
        ownerOpenidTail="id-1",
        purpose="generate",
        attempt=1,
        model="deepseek-chat",
        promptVersion="m0-q-v1",
        latencyMs=1234,
        usage=Usage(promptTokens=10, completionTokens=20, totalTokens=30),
        outcome="ok",
        createdAt=ts,
    )
    lines = [log.model_dump_json(), log.model_dump_json()]  # 故意重复一行
    (data_dir / "ai_logs.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return data_dir


def _counts():
    async def run():
        engine = create_async_engine(get_settings().TEST_DATABASE_URL)
        maker = async_sessionmaker(engine, expire_on_commit=False)
        try:
            async with maker() as db:
                out = {}
                for name, model in (
                    ("users", User),
                    ("sessions", SessionModel),
                    ("questions", QuestionModel),
                    ("answers", AnswerModel),
                    ("reports", ReportModel),
                    ("ai_logs", AiCallLogModel),
                ):
                    out[name] = int((await db.execute(select(func.count()).select_from(model))).scalar() or 0)
                return out
        finally:
            await engine.dispose()

    return asyncio.run(run())


def test_migration_dry_run_does_not_write(client, tmp_path, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "DATABASE_URL", s.TEST_DATABASE_URL)
    data_dir = _write_fixture(tmp_path)
    stats = asyncio.run(migrate(data_dir, dry_run=True))
    assert stats["sessions_total"] == 2
    assert stats["sessions_migrated"] == 2
    assert stats["ai_logs_migrated"] == 2
    assert _counts()["sessions"] == 0


def test_migration_idempotent_and_counts(client, tmp_path, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "DATABASE_URL", s.TEST_DATABASE_URL)
    data_dir = _write_fixture(tmp_path)

    stats = asyncio.run(migrate(data_dir))
    assert stats["sessions_migrated"] == 2
    assert stats["sessions_skipped"] == 0
    assert stats["questions"] == 5
    assert stats["answers"] == 5
    assert stats["reports"] == 1
    # ai_logs 两行重复 → 只迁 1 条
    assert stats["ai_logs_migrated"] == 1
    assert stats["ai_logs_skipped"] == 1
    assert stats["warnings"] == []

    counts = _counts()
    assert counts == {
        "users": 1,
        "sessions": 2,
        "questions": 5,
        "answers": 5,
        "reports": 1,
        "ai_logs": 1,
    }

    # 再跑一次：全部跳过，不重复写入
    again = asyncio.run(migrate(data_dir))
    assert again["sessions_migrated"] == 0
    assert again["sessions_skipped"] == 2
    assert again["ai_logs_migrated"] == 0
    assert again["ai_logs_skipped"] == 2
    assert _counts() == counts

    # 迁移后的会话可被 API 读取（owner 映射正确）
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    headers = {"Authorization": f"Bearer {token}"}
    resp = client.get("/api/v1/sessions/s-json-1", headers=headers)
    # 该会话归属 json-openid-1，与 dev 用户不同 → 403（证明归属映射正确，不泄露）
    assert resp.status_code == 403
    assert json.loads(resp.text)["error"]["code"] == "FORBIDDEN"
