"""domain/pagination.py · 学习记录游标（finishedAt 微秒 + 行 id，base64url）。"""

import base64
from datetime import UTC, datetime


def encode_cursor(finished_at: datetime, row_id: int) -> str:
    dt = finished_at if finished_at.tzinfo else finished_at.replace(tzinfo=UTC)
    micros = int(dt.astimezone(UTC).timestamp() * 1_000_000)
    raw = f"{micros}_{row_id}".encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_cursor(cursor: str) -> tuple[int, int]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        raw = base64.urlsafe_b64decode(padded.encode()).decode()
        micros_s, id_s = raw.split("_", 1)
        return int(micros_s), int(id_s)
    except Exception as exc:  # noqa: BLE001
        raise ValueError("invalid cursor") from exc
