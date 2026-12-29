"""scripts/migrate_json_to_mysql.py · 把 M0 本地 JSON 存储迁移到 MySQL（幂等，保留原文件）。

用法（在 server 目录）：
    .venv\\Scripts\\python.exe scripts\\migrate_json_to_mysql.py [--dry-run] [--data-dir data]
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db.engine import create_engine  # noqa: E402
from app.db.models import AiCallLogModel  # noqa: E402
from app.schemas.session import AiCallLog  # noqa: E402
from app.schemas.session import Session as SessionSchema
from app.storage.mysql_store import MySqlStore, _naive  # noqa: E402


async def migrate(data_dir: Path, *, dry_run: bool = False) -> dict:
    engine = create_engine()
    store = MySqlStore(engine)
    stats: dict = {
        "sessions_total": 0,
        "sessions_migrated": 0,
        "sessions_skipped": 0,
        "questions": 0,
        "answers": 0,
        "reports": 0,
        "ai_logs_migrated": 0,
        "ai_logs_skipped": 0,
        "warnings": [],
    }
    try:
        sessions_dir = data_dir / "sessions"
        files = sorted(sessions_dir.glob("*.json")) if sessions_dir.exists() else []
        stats["sessions_total"] = len(files)
        for f in files:
            try:
                session = SessionSchema.model_validate_json(f.read_text(encoding="utf-8"))
            except Exception as exc:  # noqa: BLE001
                stats["warnings"].append(f"{f.name}: invalid session json ({exc})")
                continue
            existing = await store.get(session.sessionId)
            if existing is not None:
                stats["sessions_skipped"] += 1
                continue
            dup = await store.find_by_request_id(session.ownerOpenid, session.requestId)
            if dup is not None:
                stats["warnings"].append(f"{f.name}: duplicate requestId {session.requestId}, skipped")
                stats["sessions_skipped"] += 1
                continue
            stats["sessions_migrated"] += 1
            stats["questions"] += len(session.questions)
            stats["answers"] += len(session.answers)
            stats["reports"] += 1 if session.report is not None else 0
            if not dry_run:
                await store.create(session)

        logs_path = data_dir / "ai_logs.jsonl"
        if logs_path.exists():
            for line in logs_path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    log = AiCallLog.model_validate_json(line)
                except Exception:  # noqa: BLE001
                    stats["warnings"].append("ai_logs.jsonl: invalid line skipped")
                    continue
                async with store.sessionmaker() as db:
                    exists = (
                        await db.execute(
                            select(AiCallLogModel.id).where(
                                AiCallLogModel.session_id == log.sessionId,
                                AiCallLogModel.purpose == log.purpose,
                                AiCallLogModel.attempt == log.attempt,
                                AiCallLogModel.created_at == _naive(log.createdAt),
                            )
                        )
                    ).first()
                if exists is not None:
                    stats["ai_logs_skipped"] += 1
                    continue
                stats["ai_logs_migrated"] += 1
                if not dry_run:
                    await store.append_ai_log(log)
    finally:
        await engine.dispose()
    return stats


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="只统计不写入")
    parser.add_argument("--data-dir", default=None, help="M0 JSON 数据目录（默认 settings.DATA_DIR）")
    args = parser.parse_args()
    data_dir = Path(args.data_dir) if args.data_dir else Path(get_settings().DATA_DIR)
    stats = asyncio.run(migrate(data_dir, dry_run=args.dry_run))
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
