"""S2 请求日志中间件测试：X-Request-Id 回传/生成 + JSON 行日志 + 错误信封带 requestId。"""

import json
import logging

from tests.helpers import get_stored  # noqa: F401  (保持 helper 引入一致性)


def test_request_id_echoed_and_generated(client):
    # 带头：原样回传
    resp = client.get("/api/v1/health", headers={"X-Request-Id": "rid-fixed-123"})
    assert resp.status_code == 200
    assert resp.headers.get("x-request-id") == "rid-fixed-123"
    # 不带：服务端生成
    resp2 = client.get("/api/v1/health")
    rid2 = resp2.headers.get("x-request-id")
    assert rid2 and len(rid2) >= 16 and rid2 != "rid-fixed-123"


def test_error_envelope_contains_request_id(client):
    resp = client.get("/api/v1/sessions/abc", headers={"X-Request-Id": "rid-err-1"})
    assert resp.status_code == 401
    err = resp.json()["error"]
    assert err["requestId"] == "rid-err-1"


def test_request_logged_as_json_line(client, caplog):
    with caplog.at_level(logging.INFO, logger="app.request"):
        client.get("/api/v1/health", headers={"X-Request-Id": "rid-log-1"})
    lines = [r.message for r in caplog.records if r.name == "app.request"]
    assert lines, "expected at least one request log line"
    entry = json.loads(lines[-1])
    assert entry["requestId"] == "rid-log-1"
    assert entry["method"] == "GET"
    assert entry["path"].endswith("/health")
    assert entry["status"] == 200
    assert isinstance(entry["latencyMs"], int)
