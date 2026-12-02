import os
from dotenv import load_dotenv

load_dotenv()

TIKTOK_CLIENT_KEY = os.getenv("TIKTOK_CLIENT_KEY")
TIKTOK_CLIENT_SECRET = os.getenv("TIKTOK_CLIENT_SECRET")
TIKTOK_REDIRECT_URI = os.getenv("TIKTOK_REDIRECT_URI")

codespace_name = os.getenv("CODESPACE_NAME")
forwarding_domain = os.getenv("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN")
CODESPACES_FRONTEND_ORIGIN = (
    f"https://{codespace_name}-5173.{forwarding_domain}"
    if os.getenv("CODESPACES") == "true" and codespace_name and forwarding_domain
    else None
)
