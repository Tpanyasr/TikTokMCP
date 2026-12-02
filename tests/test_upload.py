import os
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import main


def mp4_bytes():
    return b"\x00\x00\x00\x18ftypmp42" + (b"\x00" * 32)


def signed_client():
    client = TestClient(main.app)
    client.cookies.set("session_id", "test-session")
    main.sessions["test-session"] = {
        "tokens": {"access_token": "test-token"},
        "profile": {"open_id": "open-id", "display_name": "Test"},
        "expires_at": 9_999_999_999,
    }
    return client


def test_profile_requires_session():
    main.sessions.clear()
    client = TestClient(main.app)

    assert client.get("/tiktok/profile").json() == {"connected": False}


def test_prepare_and_upload_requires_approval(monkeypatch):
    main.sessions.clear()
    client = signed_client()

    monkeypatch.setattr(
        main,
        "upload_video",
        lambda *args: fake_upload(*args),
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
    main.sessions.clear()
    client = signed_client()

    response = client.post(
        "/tiktok/upload/prepare",
        files={"file": ("not-video.mp4", b"not an mp4", "video/mp4")},
    )

    assert response.status_code == 400
    assert "MP4" in response.json()["detail"]


def test_status_record_is_owned_by_session(monkeypatch):
    main.sessions.clear()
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
