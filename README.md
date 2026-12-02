# Creator Studio AI (TikTokMCP)

A learning-focused, MCP-powered application for generating original short-form videos and uploading user-approved content to TikTok. The goal is a natural-language creator workflow, beginning with original stick-figure animations.

## Status
The React frontend and FastAPI backend implement TikTok OAuth, approved inbox upload and session-scoped status tracking. Automated tests mock TikTok. A live sandbox upload remains to be verified. MCP, LLM integration, video generation and scheduling are planned. See [roadmap](docs/ROADMAP.md) and [architecture](docs/ARCHITECTURE.md).

## Local / Codespaces setup
Prerequisites: Node.js/npm, Python, Git. Initial Codespace had Node 24.22.2 and Python 3.14.2; use compatible versions for dependencies. A two-core Codespace is sufficient for initial API development.

From the repository root, install dependencies and run both services:

```bash
python -m venv backend/.venv # first setup only
backend/.venv/bin/python -m pip install -r backend/requirements.txt
npm ci --prefix frontend
./dev.sh
```

The script starts Vite on fixed port 5173 and FastAPI on loopback port 8000. It stops both processes when either exits or the script is interrupted. In Codespaces it prints the forwarded HTTPS browser URL and the matching TikTok callback URL.

The dev container forwards only port 5173 by default. In an existing Codespace, check the **Ports** tab and forward 5173 manually if needed. Open its **Forwarded Address** in the browser. Keep 5173 private for development and only make it public temporarily if TikTok needs to fetch a website verification file. Remove any existing forward for port 8000. The forwarding proxy supplies browser-facing HTTPS while Vite serves HTTP inside the Codespace. [GitHub Codespaces port forwarding](https://docs.github.com/en/codespaces/developing-in-a-codespace/forwarding-ports-in-your-codespace)

Outside Codespaces, `http://localhost:5173` serves the local UI. TikTok OAuth and uploads require an HTTPS frontend with a registered callback on that same origin.

## Environment variables
Configure these as GitHub Codespaces Secrets with access to this repository, or in a local ignored `.env` file for local development. Use only TikTok Dev sandbox values. Restart the Codespace after changing its secrets when necessary.

```dotenv
TIKTOK_CLIENT_KEY=<sandbox-client-key>
TIKTOK_CLIENT_SECRET=<sandbox-client-secret>
TIKTOK_REDIRECT_URI=https://<forwarded-frontend-host>/api/auth/tiktok/callback
```

Never commit real secrets or tokens. Rotate any exposed credentials. Verify configuration using `/tiktok/config/status`, which should report only a boolean. Register the exact HTTPS callback in TikTok Login Kit. If a Codespace is recreated and its URL changes, update both the registered URI and the environment setting.

## Run and verify
```bash
curl http://localhost:8000/health
curl http://localhost:8000/tiktok/config/status
```
Expected responses: `{"status":"healthy"}` and `{"configured":true}`. Open the forwarded HTTPS URL for port 5173 and confirm the frontend displays a healthy backend. Click **Connect TikTok**, authorize the sandbox target account, and confirm the profile appears. To verify the inbox workflow manually, select a small original MP4, click **Prepare Upload**, review the preview, then approve and upload. Check **Check Upload Status** and verify the inbox notification in TikTok. A backend restart clears sessions and pending approvals.

If preparation returns 403 for an invalid origin, compare the browser address with the HTTPS origin of `TIKTOK_REDIRECT_URI`. The browser address, registered callback and configured callback must agree on scheme, host and port. Opening a localhost tunnel or an old Codespace URL produces a different browser origin. Reopen the correct forwarded URL and reconnect TikTok there. Public visibility on port 5173 also exposes the proxied API.

## Testing
Run:

```bash
backend/.venv/bin/python -B -m pytest -q tests
cd frontend && npm run lint && npm run build
```

Backend tests mock TikTok transfer/status calls and verify session ownership, approval consumption, invalid media and status lookup. Never publish or upload real content in automated tests. Manual sandbox tests must be explicitly initiated by the user.

## Developer resources
- [TikTok developer documentation](https://developers.tiktok.com/)
- [TikTok Content Posting API](https://developers.tiktok.com/products/content-posting-api/)
- [Model Context Protocol](https://modelcontextprotocol.io/)
- [Python MCP SDK](https://github.com/modelcontextprotocol/python-sdk)
- [GitHub Codespaces](https://docs.github.com/en/codespaces)

## Limitations
Development prototype, not production-ready. Current OAuth uses temporary in-memory sessions; durable token storage and refresh are TBD. Legal pages are preliminary. Sandbox access does not guarantee production approval. Direct public posting and unattended publishing are not promised; comply with current TikTok rules and user consent requirements. Codespaces is not permanent hosting.
