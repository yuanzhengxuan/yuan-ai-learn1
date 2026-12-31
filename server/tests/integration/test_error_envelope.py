"""框架级 HTTP 错误也使用统一信封。"""


def test_unknown_route_uses_error_envelope(client):
    resp = client.get("/api/v1/__not_found__")
    assert resp.status_code == 404
    body = resp.json()
    assert body["ok"] is False
    assert body["error"]["code"] == "NOT_FOUND"
    assert body["error"]["retryable"] is False
    assert body["error"]["requestId"] == resp.headers["X-Request-Id"]
    assert body["error"]["requestId"]


def test_method_not_allowed_uses_error_envelope(client):
    resp = client.put("/api/v1/health")
    assert resp.status_code == 405
    body = resp.json()
    assert body["ok"] is False
    assert body["error"]["code"] == "INVALID_INPUT"
    assert body["error"]["requestId"] == resp.headers["X-Request-Id"]
