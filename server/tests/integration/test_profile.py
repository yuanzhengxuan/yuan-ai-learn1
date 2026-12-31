"""用户主动设置昵称/头像：PATCH /users/me 与 POST /users/me/avatar。"""

import base64

from app.config import get_settings

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


def _headers(client) -> dict[str, str]:
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    return {"Authorization": f"Bearer {token}"}


def test_patch_profile_updates_nickname_and_avatar(client):
    headers = _headers(client)
    resp = client.patch(
        "/api/v1/users/me",
        json={"nickname": "  小橙  ", "avatarUrl": "https://example.com/a.png"},
        headers=headers,
    )
    assert resp.status_code == 200
    user = resp.json()["data"]["user"]
    assert user["nickname"] == "小橙"
    assert user["avatarUrl"] == "https://example.com/a.png"

    me = client.get("/api/v1/users/me", headers=headers).json()["data"]["user"]
    assert me["nickname"] == "小橙"
    assert me["avatarUrl"] == "https://example.com/a.png"


def test_patch_profile_rejects_blank_long_and_unsafe_values(client):
    headers = _headers(client)
    for payload in (
        {"nickname": "   "},
        {"nickname": "x" * 21},
        {"avatarUrl": "javascript:alert(1)"},
        {"nickname": "小橙", "avatarUrl": "data:image/png;base64,xxx"},
    ):
        resp = client.patch("/api/v1/users/me", json=payload, headers=headers)
        assert resp.status_code == 400, payload
        assert resp.json()["error"]["code"] == "INVALID_INPUT"


def test_patch_profile_requires_auth(client):
    resp = client.patch("/api/v1/users/me", json={"nickname": "小橙"})
    assert resp.status_code == 401


def test_upload_avatar_saves_file_and_is_publicly_servable(client, tmp_path, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "AVATAR_DIR", str(tmp_path / "avatars"))
    monkeypatch.setattr(s, "AVATAR_MAX_BYTES", 2 * 1024 * 1024)
    headers = _headers(client)

    resp = client.post(
        "/api/v1/users/me/avatar",
        files={"file": ("me.png", PNG_1X1, "image/png")},
        headers=headers,
    )
    assert resp.status_code == 200
    avatar_url = resp.json()["data"]["avatarUrl"]
    assert avatar_url.startswith("/uploads/avatars/")
    assert avatar_url.endswith(".png")
    saved = tmp_path / "avatars" / avatar_url.rsplit("/", 1)[-1]
    assert saved.read_bytes() == PNG_1X1

    served = client.get(avatar_url)
    assert served.status_code == 200
    assert served.content == PNG_1X1


def test_upload_avatar_rejects_non_image_and_oversize(client, tmp_path, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "AVATAR_DIR", str(tmp_path / "avatars"))
    monkeypatch.setattr(s, "AVATAR_MAX_BYTES", 32)
    headers = _headers(client)
    bad = client.post(
        "/api/v1/users/me/avatar",
        files={"file": ("me.txt", b"plain text", "text/plain")},
        headers=headers,
    )
    assert bad.status_code == 400
    assert bad.json()["error"]["code"] == "INVALID_INPUT"

    too_big = client.post(
        "/api/v1/users/me/avatar",
        files={"file": ("me.png", PNG_1X1 + b"x" * 64, "image/png")},
        headers=headers,
    )
    assert too_big.status_code == 400
    assert too_big.json()["error"]["code"] == "INVALID_INPUT"


def test_upload_avatar_requires_auth_and_valid_then_persisted_url(client, tmp_path, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "AVATAR_DIR", str(tmp_path / "avatars"))
    monkeypatch.setattr(s, "AVATAR_MAX_BYTES", 2 * 1024 * 1024)

    assert client.post("/api/v1/users/me/avatar", files={"file": ("me.png", PNG_1X1, "image/png")}).status_code == 401

    headers = _headers(client)
    upload = client.post(
        "/api/v1/users/me/avatar",
        files={"file": ("me.png", PNG_1X1, "image/png")},
        headers=headers,
    ).json()["data"]["avatarUrl"]
    saved = client.patch("/api/v1/users/me", json={"avatarUrl": upload}, headers=headers)
    assert saved.status_code == 200
    assert saved.json()["data"]["user"]["avatarUrl"] == upload
    assert client.get("/api/v1/users/me", headers=headers).json()["data"]["user"]["avatarUrl"] == upload
