"""storage 单元测试：创建 / 读取 / 保存 / requestId 查找 / AI 日志。"""

import asyncio
from datetime import UTC, datetime

from app.schemas.session import AiCallLog, Session, Usage
from app.storage.json_file import JsonFileSessionStore


def _now():
    return datetime.now(UTC)


def _session(sid="s1", openid="o1", request_id="r1"):
    return Session(
        sessionId=sid,
        ownerOpenid=openid,
        requestId=request_id,
        topic="TCP 三次握手",
        createdAt=_now(),
        updatedAt=_now(),
    )


def test_create_get_save_roundtrip(tmp_path):
    store = JsonFileSessionStore(tmp_path)
    s = _session()
    asyncio.run(store.create(s))
    got = asyncio.run(store.get("s1"))
    assert got is not None
    assert got.topic == "TCP 三次握手"
    got.topic = "光合作用"
    asyncio.run(store.save(got))
    assert asyncio.run(store.get("s1")).topic == "光合作用"


def test_get_missing_returns_none(tmp_path):
    store = JsonFileSessionStore(tmp_path)
    assert asyncio.run(store.get("nope")) is None


def test_find_by_request_id(tmp_path):
    store = JsonFileSessionStore(tmp_path)
    asyncio.run(store.create(_session("s1", "o1", "r1")))
    assert asyncio.run(store.find_by_request_id("o1", "r1")).sessionId == "s1"
    assert asyncio.run(store.find_by_request_id("o2", "r1")) is None
    assert asyncio.run(store.find_by_request_id("o1", "r2")) is None


def test_append_ai_log(tmp_path):
    store = JsonFileSessionStore(tmp_path)
    log = AiCallLog(
        sessionId="s1",
        ownerOpenidTail="id",
        purpose="generate",
        attempt=1,
        model="deepseek-chat",
        promptVersion="m0-q-v1",
        latencyMs=1234,
        usage=Usage(promptTokens=10, completionTokens=20, totalTokens=30),
        outcome="ok",
        createdAt=_now(),
    )
    asyncio.run(store.append_ai_log(log))
    lines = (tmp_path / "ai_logs.jsonl").read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    import json

    parsed = json.loads(lines[0])
    assert parsed["latencyMs"] == 1234
    assert parsed["purpose"] == "generate"
