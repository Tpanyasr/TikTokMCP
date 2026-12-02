import secrets
import time
import hashlib
import logging
import httpx

from urllib.parse import urlsplit
from fastapi import FastAPI, Request, Response, HTTPException, UploadFile, File
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from config import (
    CODESPACES_FRONTEND_ORIGIN,
    TIKTOK_CLIENT_KEY,
    TIKTOK_CLIENT_SECRET,
    TIKTOK_REDIRECT_URI
)

from tiktok import (
    get_authorization_url,
    exchange_code,
    get_user_info,
    upload_video,
    get_upload_status
)

app = FastAPI(
    title="Creator Studio AI",
    version="0.1.0"
)

logger = logging.getLogger("uvicorn.error")

# Temporary server-side session storage.
sessions = {}

SESSION_TTL = 3600
MAX_VIDEO_BYTES = 64_000_000


class UploadApproval(BaseModel):
    approval_id: str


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


# ==========================================
# TikTok OAuth
# ==========================================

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
        logger.warning("TikTok OAuth API request failed")

        raise HTTPException(
            status_code=502,
            detail="TikTok API request failed"
        )

    session_id = secrets.token_urlsafe(32)

    sessions[session_id] = {
        "csrf_token": secrets.token_urlsafe(32),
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

    logger.info("TikTok authentication successful")

    return response


@app.get("/tiktok/profile")
def tiktok_profile(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    session_id = request.cookies.get("session_id")
    session = sessions.get(session_id)

    if not session:
        return {"connected": False}

    if session["expires_at"] < time.time():
        sessions.pop(session_id, None)
        return {"connected": False}

    return {
        "connected": True,
        "profile": session["profile"],
        "csrf_token": session["csrf_token"],
    }


# ==========================================
# Security and validation
# ==========================================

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


def validate_upload_origin(request: Request):
    try:
        callback = urlsplit(TIKTOK_REDIRECT_URI or "")
        if (
            callback.scheme != "https"
            or not callback.hostname
            or callback.username is not None
        ):
            raise ValueError("Expected an HTTPS callback URL")
        port = callback.port
    except ValueError:
        logger.error("Application origin is not configured")
        raise HTTPException(
            status_code=500,
            detail="Application origin not configured"
        ) from None

    host = callback.hostname
    if ":" in host:
        host = f"[{host}]"
    allowed_origin = f"https://{host}"
    if port is not None and port != 443:
        allowed_origin += f":{port}"

    origins = request.headers.getlist("origin")
    fetch_site = request.headers.getlist("sec-fetch-site")
    if origins == [allowed_origin] and fetch_site in ([], ["same-origin"]):
        return

    # Codespaces can rewrite Origin to the port's internal HTTP address.
    # Referer still identifies the HTTPS page that initiated the request.
    referers = request.headers.getlist("referer")
    if (
        CODESPACES_FRONTEND_ORIGIN == allowed_origin
        and origins == ["http://localhost:5173"]
        and fetch_site == ["same-origin"]
        and len(referers) == 1
        and referers[0].startswith(f"{allowed_origin}/")
    ):
        return

    raise HTTPException(
        status_code=403,
        detail="Invalid request origin. Open the app using its configured HTTPS URL."
    )


def require_upload_session(request: Request):
    session = require_session(request)
    validate_upload_origin(request)

    tokens = request.headers.getlist("x-csrf-token")
    if len(tokens) != 1 or not secrets.compare_digest(
        tokens[0].encode(), session["csrf_token"].encode()
    ):
        raise HTTPException(
            status_code=403,
            detail="Invalid upload security token. Reload the page and try again."
        )

    return session


def validate_mp4(video_bytes: bytes):
    if not video_bytes:
        raise HTTPException(
            status_code=400,
            detail="Video must not be empty"
        )

    if len(video_bytes) > MAX_VIDEO_BYTES:
        raise HTTPException(
            status_code=400,
            detail="Video must be 64 MB or less"
        )

    if (
        len(video_bytes) < 12
        or video_bytes[4:8] != b"ftyp"
    ):
        raise HTTPException(
            status_code=400,
            detail="File must contain a valid MP4 container"
        )


# ==========================================
# Video upload preparation
# ==========================================

@app.post("/tiktok/upload/prepare")
async def prepare_tiktok_upload(
    request: Request,
    file: UploadFile = File(...)
):
    session = require_upload_session(request)

    try:
        if file.content_type != "video/mp4":
            raise HTTPException(
                status_code=400,
                detail="Only MP4 videos are supported"
            )

        video_bytes = await file.read(MAX_VIDEO_BYTES + 1)

    finally:
        await file.close()

    validate_mp4(video_bytes)

    approval_id = secrets.token_urlsafe(32)
    video_hash = hashlib.sha256(video_bytes).hexdigest()
    filename = file.filename or "upload.mp4"

    session.setdefault("pending_uploads", {})[approval_id] = {
        "video_bytes": video_bytes,
        "filename": filename,
        "sha256": video_hash,
        "size": len(video_bytes),
        "created_at": time.time()
    }

    logger.info(
        "Video prepared successfully. Size: %d bytes",
        len(video_bytes)
    )

    return {
        "approval_id": approval_id,
        "filename": filename,
        "size": len(video_bytes),
        "sha256": video_hash
    }


# ==========================================
# TikTok video upload
# ==========================================

@app.post("/tiktok/upload")
async def tiktok_upload(
    request: Request,
    approval: UploadApproval
):
    session = require_upload_session(request)

    pending_uploads = session.setdefault(
        "pending_uploads", {}
    )

    pending = pending_uploads.pop(
        approval.approval_id,
        None
    )

    if not pending:
        raise HTTPException(
            status_code=404,
            detail="Upload approval not found or already consumed"
        )

    try:
        logger.info("Starting TikTok video upload")

        result = await upload_video(
            session["tokens"]["access_token"],
            pending["video_bytes"]
        )

        upload_record = {
            "publish_id": result["publish_id"],
            "status": result["status"],
            "filename": pending["filename"],
            "size": pending["size"],
            "sha256": pending["sha256"],
            "created_at": time.time()
        }

        session.setdefault("uploads", {})[
            result["publish_id"]
        ] = upload_record

        logger.info("TikTok video upload completed")

        return upload_record

    except httpx.HTTPStatusError as error:
        logger.warning(
            "TikTok upload HTTP error: %s",
            error.response.status_code
        )

        raise HTTPException(
            status_code=502,
            detail="TikTok rejected the video upload"
        )

    except (httpx.HTTPError, ValueError, KeyError) as error:
        logger.warning(
            "TikTok upload failed: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=502,
            detail="TikTok video upload failed"
        )


# ==========================================
# Upload status tracking
# ==========================================

@app.get("/tiktok/upload/{publish_id}")
async def tiktok_upload_status(
    publish_id: str,
    request: Request
):
    session = require_session(request)

    uploads = session.get("uploads", {})

    if publish_id not in uploads:
        raise HTTPException(
            status_code=404,
            detail="Upload not found"
        )

    try:
        result = await get_upload_status(
            session["tokens"]["access_token"],
            publish_id
        )

        status = result.get("status", "unknown")

        uploads[publish_id]["status"] = status

        return {
            "publish_id": publish_id,
            "status": status,
            "details": result
        }

    except (httpx.HTTPError, ValueError, KeyError) as error:
        logger.warning(
            "Upload status request failed: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve upload status"
        )


@app.get("/tiktok/uploads")
def tiktok_uploads(request: Request):
    session = require_session(request)
    uploads = session.get("uploads", {})

    return {
        "uploads": [
            uploads[publish_id]
            for publish_id in reversed(list(uploads))
        ]
    }
