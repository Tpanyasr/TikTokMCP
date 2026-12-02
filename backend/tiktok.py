
from urllib.parse import urlencode
import httpx

from config import (
    TIKTOK_CLIENT_KEY,
    TIKTOK_CLIENT_SECRET,
    TIKTOK_REDIRECT_URI
)

AUTH_URL = "https://www.tiktok.com/v2/auth/authorize/"
TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
USER_URL = "https://open.tiktokapis.com/v2/user/info/"

SCOPES = "user.info.basic,video.upload"


def get_authorization_url(state: str):
    params = {
        "client_key": TIKTOK_CLIENT_KEY,
        "response_type": "code",
        "scope": SCOPES,
        "redirect_uri": TIKTOK_REDIRECT_URI,
        "state": state
    }

    return f"{AUTH_URL}?{urlencode(params)}"


async def exchange_code(code: str):
    payload = {
        "client_key": TIKTOK_CLIENT_KEY,
        "client_secret": TIKTOK_CLIENT_SECRET,
        "code": code,
        "grant_type": "authorization_code",
        "redirect_uri": TIKTOK_REDIRECT_URI
    }

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            TOKEN_URL,
            data=payload
        )
        response.raise_for_status()
        data = response.json()

    if "access_token" not in data:
        raise ValueError("Token exchange failed")

    return data


async def get_user_info(access_token: str):
    headers = {
        "Authorization": f"Bearer {access_token}"
    }

    params = {
        "fields": "open_id,avatar_url,display_name"
    }

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(
            USER_URL,
            headers=headers,
            params=params
        )
        response.raise_for_status()
        data = response.json()

    if data.get("error", {}).get("code") != "ok":
        raise ValueError("Profile request failed")

    return data["data"]["user"]



UPLOAD_URL = (
    "https://open.tiktokapis.com/v2/"
    "post/publish/inbox/video/init/"
)

STATUS_URL = (
    "https://open.tiktokapis.com/v2/"
    "post/publish/status/fetch/"
)


async def upload_video(
    access_token: str,
    video_bytes: bytes
):
    video_size = len(video_bytes)

    if not 0 < video_size <= 64_000_000:
        raise ValueError("Unsupported video size")

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    payload = {
        "source_info": {
            "source": "FILE_UPLOAD",
            "video_size": video_size,
            "chunk_size": video_size,
            "total_chunk_count": 1
        }
    }

    async with httpx.AsyncClient(timeout=120) as client:

        # Step 1: Initialize upload
        response = await client.post(
            UPLOAD_URL,
            headers=headers,
            json=payload
        )

        response.raise_for_status()
        result = response.json()

        if result.get("error", {}).get("code") != "ok":
            raise ValueError("Upload initialization failed")

        upload_url = result["data"]["upload_url"]
        publish_id = result["data"]["publish_id"]

        # Step 2: Transfer video
        upload_headers = {
            "Content-Type": "video/mp4",
            "Content-Length": str(video_size),
            "Content-Range": (
                f"bytes 0-{video_size - 1}/{video_size}"
            )
        }

        upload_response = await client.put(
            upload_url,
            headers=upload_headers,
            content=video_bytes
        )

        upload_response.raise_for_status()

    return {
        "publish_id": publish_id,
        "status": "uploaded"
    }


async def get_upload_status(
    access_token: str,
    publish_id: str
):
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            STATUS_URL,
            headers={
                "Authorization": f"Bearer {access_token}"
            },
            json={"publish_id": publish_id}
        )

        response.raise_for_status()
        result = response.json()

        if result.get("error", {}).get("code") != "ok":
            raise ValueError("Status request failed")

        return result["data"]
