
import secrets
import time
import httpx

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import RedirectResponse
from fastapi import UploadFile, File
from tiktok import upload_video, get_upload_status

from config import (
    TIKTOK_CLIENT_KEY,
    TIKTOK_CLIENT_SECRET,
    TIKTOK_REDIRECT_URI
)

from tiktok import (
    get_authorization_url,
    exchange_code,
    get_user_info
)

app = FastAPI(
    title="Creator Studio AI",
    version="0.1.0"
)

# Temporary server-side session storage.
sessions = {}
SESSION_TTL = 3600


@app.get("/")
def root():
    return {"message": "Creator Studio AI Backend"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/tiktok/config/status")
def tiktok_config_status():
    return {
        "configured": all([
            TIKTOK_CLIENT_KEY,
            TIKTOK_CLIENT_SECRET,
            TIKTOK_REDIRECT_URI
        ])
    }


@app.get("/auth/tiktok")
def tiktok_login():
    state = secrets.token_urlsafe(32)

    response = RedirectResponse(
        get_authorization_url(state),
        status_code=302
    )

    response.set_cookie(
        key="oauth_state",
        value=state,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=600
    )

    return response


@app.get("/auth/tiktok/callback")
async def tiktok_callback(
    request: Request,
    code: str = "",
    state: str = "",
    error: str = ""
):
    saved_state = request.cookies.get("oauth_state")

    if not saved_state or not secrets.compare_digest(
        saved_state, state
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid OAuth state"
        )

    if error or not code:
        raise HTTPException(
            status_code=400,
            detail="TikTok authorization unsuccessful"
        )

    try:
        tokens = await exchange_code(code)
        profile = await get_user_info(
            tokens["access_token"]
        )
    except (httpx.HTTPError, ValueError, KeyError):
        raise HTTPException(
            status_code=502,
            detail="TikTok API request failed"
        )

    session_id = secrets.token_urlsafe(32)

    sessions[session_id] = {
        "tokens": tokens,
        "profile": profile,
        "expires_at": time.time() + SESSION_TTL
    }

    old_session = request.cookies.get("session_id")
    if old_session:
        sessions.pop(old_session, None)

    response = RedirectResponse(
        url="/",
        status_code=303
    )

    response.delete_cookie("oauth_state")

    response.set_cookie(
        key="session_id",
        value=session_id,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=SESSION_TTL
    )

    return response


@app.get("/tiktok/profile")
def tiktok_profile(request: Request):
    session_id = request.cookies.get("session_id")
    session = sessions.get(session_id)

    if not session:
        return {"connected": False}

    if session["expires_at"] < time.time():
        sessions.pop(session_id, None)
        return {"connected": False}

    return {
        "connected": True,
        "profile": session["profile"]
    }


def require_session(request: Request):
    session_id = request.cookies.get("session_id")
    session = sessions.get(session_id)

    if not session:
        raise HTTPException(
            status_code=401,
            detail="Connect TikTok first"
        )

    if session["expires_at"] < time.time():
        sessions.pop(session_id, None)
        raise HTTPException(
            status_code=401,
            detail="Session expired"
        )

    return session


@app.post("/tiktok/upload")
async def tiktok_upload(
    request: Request,
    file: UploadFile = File(...)
):
    session = require_session(request)

    if request.headers.get("origin") != (
        TIKTOK_REDIRECT_URI.split("/api/")[0]
    ):
        raise HTTPException(
            status_code=403,
            detail="Invalid request origin"
        )

    if file.content_type != "video/mp4":
        raise HTTPException(
            status_code=400,
            detail="Only MP4 videos are supported"
        )

    video_bytes = await file.read(64_000_001)
    await file.close()

    if not video_bytes or len(video_bytes) > 64_000_000:
        raise HTTPException(
            status_code=400,
            detail="Video must be between 1 byte and 64 MB"
        )

    try:
        result = await upload_video(
            session["tokens"]["access_token"],
            video_bytes
        )

        session.setdefault("uploads", set()).add(
            result["publish_id"]
        )

        return result

    except (httpx.HTTPError, ValueError, KeyError):
        raise HTTPException(
            status_code=502,
            detail="TikTok video upload failed"
        )


@app.get("/tiktok/upload/{publish_id}")
async def tiktok_upload_status(
    publish_id: str,
    request: Request
):
    session = require_session(request)

    if publish_id not in session.get("uploads", set()):
        raise HTTPException(
            status_code=404,
            detail="Upload not found"
        )

    try:
        return await get_upload_status(
            session["tokens"]["access_token"],
            publish_id
        )
    except (httpx.HTTPError, ValueError, KeyError):
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve upload status"
        )
