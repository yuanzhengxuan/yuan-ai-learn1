"""Alembic 环境：从 DATABASE_URL / ALEMBIC_DATABASE_URL 读取 MySQL 连接串（同步 PyMySQL 驱动）。"""

import os
import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import create_engine, pool

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app.db.models  # noqa: F401,E402  (注册模型到 metadata)
from app.config import get_settings  # noqa: E402
from app.db.base import Base  # noqa: E402

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _sync_url() -> str:
    url = os.environ.get("ALEMBIC_DATABASE_URL") or get_settings().DATABASE_URL
    if not url:
        raise RuntimeError("DATABASE_URL 未配置（或通过 ALEMBIC_DATABASE_URL 指定）")
    return url.replace("+aiomysql", "+pymysql")


def run_migrations_offline() -> None:
    context.configure(
        url=_sync_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_engine(_sync_url(), poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
