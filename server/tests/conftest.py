"""pytest 全局夹具：MySQL 测试库（Alembic 迁移 + 每测试清表）。"""

import asyncio
import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import get_settings

SERVER_DIR = Path(__file__).resolve().parent.parent


def _run_alembic_upgrade(url: str) -> None:
    env = os.environ.copy()
    env["ALEMBIC_DATABASE_URL"] = url
    r = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=str(SERVER_DIR),
        env=env,
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        raise RuntimeError(f"alembic upgrade head failed:\n{r.stdout}\n{r.stderr}")


@pytest.fixture(scope="session")
def test_db_url() -> str:
    url = get_settings().TEST_DATABASE_URL
    if not url:
        raise RuntimeError("TEST_DATABASE_URL 未配置（请在 server/.env 配置测试库连接串）")
    _run_alembic_upgrade(url)
    return url


@pytest.fixture(autouse=True)
def clean_db(test_db_url):
    """每个测试前清空业务表（保留 alembic_version）。"""
    tables = [
        "wrongbook_dismissals",
        "share_snapshots",
        "reports",
        "answers",
        "questions",
        "ai_call_logs",
        "sessions",
        "users",
    ]

    async def truncate():
        engine = create_async_engine(test_db_url)
        try:
            async with engine.begin() as conn:
                await conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
                for t in tables:
                    await conn.execute(text(f"TRUNCATE TABLE {t}"))
                await conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))
        finally:
            await engine.dispose()

    asyncio.run(truncate())
    yield


@pytest.fixture(autouse=True)
def deterministic_limits(monkeypatch):
    """开发机的临时额度覆盖不应改变测试断言口径。"""
    s = get_settings()
    monkeypatch.setattr(s, "DAILY_GROUP_LIMIT", 3)
    monkeypatch.setattr(s, "HOURLY_LIMIT_PER_OPENID", 10)
    monkeypatch.setattr(s, "DAILY_SESSION_CAP", 50)
    monkeypatch.setattr(s, "GENERATING_STALE_SECONDS", 300)




@pytest.fixture
def client(test_db_url, monkeypatch):
    """TestClient + 应用 lifespan 指向测试库（MySQL）。"""
    from fastapi.testclient import TestClient

    from app.main import app

    s = get_settings()
    monkeypatch.setattr(s, "DATABASE_URL", test_db_url)
    c = TestClient(app)
    c.__enter__()
    yield c
    c.__exit__(None, None, None)
