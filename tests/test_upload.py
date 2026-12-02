import os
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import main


ORIGIN = "https://test-space-5173.app.github.dev"
CALLBACK = f"{ORIGIN}/api/auth/tiktok/callback"


@pytest.fixture(autouse=True)
def configure_app(monkeypatch):
    monkeypatch.setattr(main, "TIKTOK_REDIRECT_URI", CALLBACK)
    monkeypatch.setattr(main, "CODESPACES_FRONTEND_ORIGIN", None)
    main.sessions.clear()
    yield
    main.sessions.clear()


def mp4_bytes():
    return b"\x00\x00\x00\x18ftypmp42" + (b"\x00" * 32)


def signed_client(session_id="test-session"):
    csrf_token = f"csrf-{session_id}"
    client = TestClient(
        main.app, base_url=ORIGIN,
        headers={"Origin": ORIGIN, "X-CSRF-Token": csrf_token},
    )
    client.cookies.set("session_id", session_id)
    main.sessions[session_id] = {
        "csrf_token": csrf_token,
        "tokens": {"access_token": "test-token"},
        "profile": {"open_id": "open-id", "display_name": "Test"},
        "expires_at": 9_999_999_999,
    }
    return client


def test_profile_requires_session():
    client = TestClient(main.app)

    assert client.get("/tiktok/profile").json() == {"connected": False}


def test_prepare_and_upload_requires_approval(monkeypatch):
    client = signed_client()

    monkeypatch.setattr(
        main,
        "upload_video",
        fake_upload,
    )

    prepared = client.post(
        "/tiktok/upload/prepare",
        files={"file": ("clip.mp4", mp4_bytes(), "video/mp4")},
    )
    assert prepared.status_code == 200
    approval = prepared.json()["approval_id"]

    rejected = client.post(
        "/tiktok/upload",
        json={"approval_id": "invalid"},
    )
    assert rejected.status_code == 404

    foreign = signed_client("different-session").post(
        "/tiktok/upload", json={"approval_id": approval}
    )
    assert foreign.status_code == 404

    uploaded = client.post(
        "/tiktok/upload",
        json={"approval_id": approval},
    )
    assert uploaded.status_code == 200
    assert uploaded.json()["publish_id"] == "publish-123"

    consumed = client.post(
        "/tiktok/upload",
        json={"approval_id": approval},
    )
    assert consumed.status_code == 404


async def fake_upload(access_token, video_bytes):
    assert access_token == "test-token"
    assert video_bytes.startswith(b"\x00\x00\x00\x18ftyp")
    return {"publish_id": "publish-123", "status": "uploaded"}


def test_invalid_mp4_rejected():
    client = signed_client()

    response = client.post(
        "/tiktok/upload/prepare",
        files={"file": ("not-video.mp4", b"not an mp4", "video/mp4")},
    )

    assert response.status_code == 400
    assert "MP4" in response.json()["detail"]


def test_status_record_is_owned_by_session(monkeypatch):
    client = signed_client()
    main.sessions["test-session"]["uploads"] = {
        "publish-123": {
            "publish_id": "publish-123",
            "status": "uploaded",
            "filename": "clip.mp4",
            "size": len(mp4_bytes()),
            "sha256": "test",
            "created_at": 1,
        }
    }

    async def fake_status(access_token, publish_id):
        return {"status": "PROCESSING"}

    monkeypatch.setattr(main, "get_upload_status", fake_status)

    response = client.get("/tiktok/upload/publish-123")
    assert response.status_code == 200
    assert response.json()["status"] == "PROCESSING"

    foreign = client.get("/tiktok/upload/publish-foreign")
    assert foreign.status_code == 404


@pytest.mark.parametrize("origin_headers", [
    [],
    [("Origin", "null")],
    [("Origin", "http://localhost:5173")],
    [("Origin", "http://test-space-5173.app.github.dev")],
    [("Origin", f"{ORIGIN}.example.com")],
    [("Origin", ORIGIN), ("Origin", ORIGIN)],
    [("Origin", ORIGIN), ("Sec-Fetch-Site", "same-site")],
])
def test_upload_posts_reject_untrusted_origins(origin_headers):
    client = signed_client()
    prepared = client.post(
        "/tiktok/upload/prepare",
        files={"file": ("clip.mp4", mp4_bytes(), "video/mp4")},
    )
    assert prepared.status_code == 200
    approval = prepared.json()["approval_id"]
    del client.headers["Origin"]

    response = client.post(
        "/tiktok/upload/prepare",
        files={"file": ("clip.mp4", mp4_bytes(), "video/mp4")},
        headers=origin_headers,
    )
    assert response.status_code == 403

    response = client.post(
        "/tiktok/upload",
        json={"approval_id": approval},
        headers=origin_headers,
    )
    assert response.status_code == 403
    assert list(main.sessions["test-session"]["pending_uploads"]) == [approval]


@pytest.mark.parametrize(("codespaces_origin", "referer", "fetch_site", "accepted"), [
    (ORIGIN, f"{ORIGIN}/", "same-origin", True),
    (None, f"{ORIGIN}/", "same-origin", False),
    ("https://other-space-5173.app.github.dev", f"{ORIGIN}/", "same-origin", False),
    (ORIGIN, "", "same-origin", False),
    (ORIGIN, f"{ORIGIN}.example.com/", "same-origin", False),
    (ORIGIN, f"{ORIGIN}@example.com/", "same-origin", False),
    (ORIGIN, f"{ORIGIN}/", "", False),
    (ORIGIN, f"{ORIGIN}/", "cross-site", False),
])
def test_codespaces_rewritten_origin(monkeypatch, codespaces_origin, referer, fetch_site, accepted):
    monkeypatch.setattr(main, "CODESPACES_FRONTEND_ORIGIN", codespaces_origin)
    monkeypatch.setattr(main, "upload_video", fake_upload)
    client = signed_client()
    files = {"file": ("clip.mp4", mp4_bytes(), "video/mp4")}
    approval = client.post("/tiktok/upload/prepare", files=files).json()["approval_id"]
    headers = {
        "Origin": "http://localhost:5173",
        "Referer": referer,
        "Sec-Fetch-Site": fetch_site,
        "X-Forwarded-Host": "test-space-5173.app.github.dev",
        "X-Forwarded-Proto": "https",
    }
    prepare = client.post("/tiktok/upload/prepare", files=files, headers=headers)
    upload = client.post("/tiktok/upload", json={"approval_id": approval}, headers=headers)
    assert prepare.status_code == upload.status_code == (200 if accepted else 403)
    replay = client.post("/tiktok/upload", json={"approval_id": approval})
    assert replay.status_code == (404 if accepted else 200)


@pytest.mark.parametrize("token_headers", [
    [],
    [("X-CSRF-Token", "wrong")],
    [("X-CSRF-Token", "csrf-different-session")],
    [("X-CSRF-Token", "csrf-test-session"), ("X-CSRF-Token", "csrf-test-session")],
])
@pytest.mark.parametrize("rewritten_origin", [False, True])
def test_upload_posts_require_session_csrf_token(monkeypatch, token_headers, rewritten_origin):
    client = signed_client()
    signed_client("different-session")
    files = {"file": ("clip.mp4", mp4_bytes(), "video/mp4")}
    approval = client.post("/tiktok/upload/prepare", files=files).json()["approval_id"]
    del client.headers["X-CSRF-Token"]
    if rewritten_origin:
        monkeypatch.setattr(main, "CODESPACES_FRONTEND_ORIGIN", ORIGIN)
        client.headers.update({
            "Origin": "http://localhost:5173",
            "Referer": f"{ORIGIN}/",
            "Sec-Fetch-Site": "same-origin",
        })
    prepared = client.post("/tiktok/upload/prepare", files=files, headers=token_headers)
    uploaded = client.post("/tiktok/upload", json={"approval_id": approval}, headers=token_headers)
    assert prepared.status_code == uploaded.status_code == 403
    assert "security token" in prepared.json()["detail"]
    assert "security token" in uploaded.json()["detail"]
    assert list(main.sessions["test-session"]["pending_uploads"]) == [approval]


@pytest.mark.parametrize("callback", [None, "http://localhost:5173/callback", "https://[invalid"])
def test_upload_fails_closed_if_https_callback_is_unconfigured(monkeypatch, callback):
    monkeypatch.setattr(main, "TIKTOK_REDIRECT_URI", callback)
    response = signed_client().post(
        "/tiktok/upload/prepare",
        files={"file": ("clip.mp4", mp4_bytes(), "video/mp4")},
    )
    assert response.status_code == 500


def test_upload_requires_session_even_with_trusted_origin():
    client = TestClient(main.app, base_url=ORIGIN, headers={"Origin": ORIGIN})
    response = client.post(
        "/tiktok/upload/prepare",
        files={"file": ("clip.mp4", mp4_bytes(), "video/mp4")},
    )
    assert response.status_code == 401


def test_oauth_session_can_prepare_upload(monkeypatch):
    from urllib.parse import parse_qs, urlsplit

    async def exchange_code(code):
        assert code == "test-code"
        return {"access_token": "test-token"}

    async def get_user_info(token):
        assert token == "test-token"
        return {"open_id": "test-account"}

    monkeypatch.setattr(main, "exchange_code", exchange_code)
    monkeypatch.setattr(main, "get_user_info", get_user_info)
    client = TestClient(main.app, base_url=ORIGIN, follow_redirects=False)
    login = client.get("/auth/tiktok")
    assert login.status_code == 302
    state = parse_qs(urlsplit(login.headers["location"]).query)["state"][0]
    assert "Secure" in login.headers["set-cookie"]
    assert "HttpOnly" in login.headers["set-cookie"]

    callback = "/auth/tiktok/callback"
    invalid = client.get(callback, params={"code": "test-code", "state": "wrong"})
    assert invalid.status_code == 400

    result = client.get(callback, params={"code": "test-code", "state": state})
    assert result.status_code == 303
    assert result.headers["location"] == "/"
    session_cookie = next(
        cookie for cookie in result.headers.get_list("set-cookie")
        if cookie.startswith("session_id=")
    )
    assert "Secure" in session_cookie
    assert "HttpOnly" in session_cookie
    replay = client.get(callback, params={"code": "test-code", "state": state})
    assert replay.status_code == 400
    profile = client.get("/tiktok/profile")
    assert profile.headers["Cache-Control"] == "no-store"
    account = profile.json()
    assert account["connected"] is True
    assert account["profile"] == {"open_id": "test-account"}
    assert account["csrf_token"] == main.sessions[client.cookies["session_id"]]["csrf_token"]
    prepared = client.post(
        "/tiktok/upload/prepare",
        files={"file": ("clip.mp4", mp4_bytes(), "video/mp4")},
        headers={"Origin": ORIGIN, "X-CSRF-Token": account["csrf_token"]},
    )
    assert prepared.status_code == 200


def test_each_upload_route_is_registered_once():
    for method, path in [
        ("POST", "/tiktok/upload/prepare"),
        ("POST", "/tiktok/upload"),
        ("GET", "/tiktok/upload/{publish_id}"),
        ("GET", "/tiktok/uploads"),
    ]:
        assert sum(
            route.path == path and method in route.methods
            for route in main.app.routes
        ) == 1
