"""测试辅助：每次用独立事件循环 + 独立异步引擎访问 MySQL 测试库（避免跨事件循环复用连接池）。"""

import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import get_settings
from app.db.models import AiCallLogModel
from app.schemas.session import Session
from app.storage.mysql_store import MySqlStore


def _with_store(fn):
    async def run():
        engine = create_async_engine(get_settings().TEST_DATABASE_URL)
        store = MySqlStore(engine)
        try:
            return await fn(store)
        finally:
            await engine.dispose()

    return asyncio.run(run())


def get_stored(session_id: str) -> Session | None:
    return _with_store(lambda s: s.get(session_id))


def create_stored(session: Session) -> None:
    _with_store(lambda s: s.create(session))


def get_ai_logs(session_id: str | None = None) -> list[AiCallLogModel]:
    async def run():
        engine = create_async_engine(get_settings().TEST_DATABASE_URL)
        maker = async_sessionmaker(engine, expire_on_commit=False)
        try:
            async with maker() as db:
                q = select(AiCallLogModel).order_by(AiCallLogModel.id)
                if session_id is not None:
                    q = q.where(AiCallLogModel.session_id == session_id)
                return list((await db.execute(q)).scalars().all())
        finally:
            await engine.dispose()

    return asyncio.run(run())
