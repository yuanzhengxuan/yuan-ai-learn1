"""S1 数据库基础设施测试：Alembic 迁移建表 + 异步引擎读写（MySQL 测试库）。"""

import asyncio
from datetime import UTC, datetime

from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.models import User

EXPECTED_TABLES = {
    "users",
    "sessions",
    "questions",
    "answers",
    "reports",
    "share_snapshots",
    "ai_call_logs",
}


def test_migrations_create_all_tables(test_db_url):
    async def check():
        engine = create_async_engine(test_db_url)
        try:
            async with engine.connect() as conn:
                names = await conn.run_sync(lambda sync_conn: inspect(sync_conn).get_table_names())
            return set(names)
        finally:
            await engine.dispose()

    tables = asyncio.run(check())
    missing = EXPECTED_TABLES - tables
    assert not missing, f"missing tables: {missing}"
    assert "alembic_version" in tables


def test_async_engine_user_roundtrip(test_db_url):
    async def run():
        engine = create_async_engine(test_db_url)
        maker = async_sessionmaker(engine, expire_on_commit=False)
        now = datetime.now(UTC).replace(tzinfo=None)
        try:
            async with maker() as session:
                session.add(
                    User(
                        user_id="u" * 32,
                        openid="openid-roundtrip",
                        nickname="微信用户",
                        avatar_url="",
                        created_at=now,
                        last_login_at=now,
                    )
                )
                await session.commit()
            async with maker() as session:
                row = (await session.execute(text("SELECT user_id, nickname FROM users WHERE openid=:o"), {"o": "openid-roundtrip"})).first()
                return row
        finally:
            await engine.dispose()

    row = asyncio.run(run())
    assert row is not None
    assert row[0] == "u" * 32
    assert row[1] == "微信用户"
