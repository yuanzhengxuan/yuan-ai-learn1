"""校验 server/docs/schema.sql 与 MySQL 实际表结构是否一致（列集合 + 类型关键字）。"""

import asyncio
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402

from app.config import get_settings  # noqa: E402

SCHEMA = Path(__file__).resolve().parent.parent / "docs" / "schema.sql"


def parse_schema(path: Path) -> dict[str, dict[str, str]]:
    """从 schema.sql 解析 表 -> {列名: 类型小写}。"""
    sql = path.read_text(encoding="utf-8")
    tables: dict[str, dict[str, str]] = {}
    for m in re.finditer(r"CREATE TABLE IF NOT EXISTS `(\w+)` \((.*?)\n\) ENGINE", sql, re.S):
        table, body = m.group(1), m.group(2)
        cols: dict[str, str] = {}
        for line in body.splitlines():
            line = line.strip()
            cm = re.match(r"`(\w+)`\s+([A-Z]+(?:\(\d+\))?)", line)
            if cm and not line.upper().startswith(("PRIMARY", "UNIQUE", "KEY", "CONSTRAINT")):
                cols[cm.group(1)] = cm.group(2).lower()
        tables[table] = cols
    return tables


async def actual_columns(url: str) -> dict[str, dict[str, str]]:
    engine = create_async_engine(url)
    try:
        async with engine.connect() as conn:
            rows = (
                await conn.execute(
                    text(
                        "SELECT TABLE_NAME, COLUMN_NAME, COLUMN_TYPE FROM information_schema.COLUMNS "
                        "WHERE TABLE_SCHEMA = DATABASE() ORDER BY TABLE_NAME, ORDINAL_POSITION"
                    )
                )
            ).all()
        result: dict[str, dict[str, str]] = {}
        for table, col, ctype in rows:
            result.setdefault(table, {})[col] = str(ctype).lower()
        return result
    finally:
        await engine.dispose()


def normalize(t: str) -> str:
    # datetime(6) vs datetime；bigint unsigned vs bigint；tinyint(1) vs tinyint(1)
    t = t.replace(" unsigned", "").replace("datetime(6)", "datetime")
    return t


async def main() -> int:
    declared = parse_schema(SCHEMA)
    actual = await actual_columns(get_settings().DATABASE_URL)
    # Alembic 内部迁移版本表，不属于业务表结构
    actual.pop("alembic_version", None)
    ok = True
    for table in sorted(actual):
        if table not in declared:
            print(f"[MISS-IN-SQL] {table}")
            ok = False
            continue
        dcols, acols = declared[table], actual[table]
        for col in sorted(set(acols) | set(dcols)):
            if col not in dcols:
                print(f"[MISS-IN-SQL] {table}.{col}")
                ok = False
            elif col not in acols:
                print(f"[MISS-IN-DB ] {table}.{col}")
                ok = False
            elif normalize(dcols[col]) != normalize(acols[col]):
                print(f"[TYPE-DIFF  ] {table}.{col}: sql={dcols[col]} db={acols[col]}")
                ok = False
    for table in sorted(set(declared) - set(actual)):
        print(f"[MISS-IN-DB ] {table}")
        ok = False
    print("tables compared:", len(actual))
    print("RESULT:", "IN SYNC" if ok else "OUT OF SYNC")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
