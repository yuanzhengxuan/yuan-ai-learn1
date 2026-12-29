"""app/db/engine.py · SQLAlchemy 2.x 异步引擎 / 会话工厂。"""

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.config import get_settings


def create_engine_from_url(
    url: str,
    *,
    pool_size: int = 10,
    max_overflow: int = 20,
    pool_recycle: int = 1800,
) -> AsyncEngine:
    return create_async_engine(
        url,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_recycle=pool_recycle,
        pool_pre_ping=True,
        future=True,
    )


def create_engine() -> AsyncEngine:
    s = get_settings()
    if not s.DATABASE_URL:
        raise RuntimeError("DATABASE_URL 未配置（请在 server/.env 配置 MySQL 连接串）")
    return create_engine_from_url(
        s.DATABASE_URL,
        pool_size=s.DB_POOL_SIZE,
        max_overflow=s.DB_MAX_OVERFLOW,
        pool_recycle=s.DB_POOL_RECYCLE,
    )


def create_sessionmaker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
