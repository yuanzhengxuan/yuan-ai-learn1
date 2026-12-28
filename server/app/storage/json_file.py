"""storage/json_file.py · M0 临时实现：一会话一 JSON 文件，原子写 + 进程内锁。"""

import asyncio
import json
import os
from pathlib import Path

from app.schemas.session import AiCallLog, Session


class JsonFileSessionStore:
    def __init__(self, data_dir: str | Path):
        self.root = Path(data_dir)
        self.sessions_dir = self.root / "sessions"
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self._lock = asyncio.Lock()

    def _path(self, session_id: str) -> Path:
        return self.sessions_dir / f"{session_id}.json"

    def _write_atomic(self, path: Path, text: str) -> None:
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)

    async def create(self, session: Session) -> None:
        async with self._lock:
            path = self._path(session.sessionId)
            if path.exists():
                raise FileExistsError(session.sessionId)
            self._write_atomic(path, session.model_dump_json(indent=2))

    async def get(self, session_id: str) -> Session | None:
        path = self._path(session_id)
        if not path.exists():
            return None
        try:
            return Session.model_validate_json(path.read_text(encoding="utf-8"))
        except ValueError:
            return None

    async def save(self, session: Session) -> None:
        async with self._lock:
            self._write_atomic(self._path(session.sessionId), session.model_dump_json(indent=2))

    async def find_by_request_id(self, openid: str, request_id: str) -> Session | None:
        for path in self.sessions_dir.glob("*.json"):
            try:
                s = Session.model_validate_json(path.read_text(encoding="utf-8"))
            except ValueError:
                continue
            if s.ownerOpenid == openid and s.requestId == request_id:
                return s
        return None

    async def append_ai_log(self, log: AiCallLog) -> None:
        async with self._lock:
            self.root.mkdir(parents=True, exist_ok=True)
            with (self.root / "ai_logs.jsonl").open("a", encoding="utf-8") as f:
                f.write(json.dumps(log.model_dump(mode="json"), ensure_ascii=False) + "\n")
