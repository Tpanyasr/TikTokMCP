# Creator Studio AI (TikTokMCP)

A learning-focused, MCP-powered application for generating original short-form videos and uploading user-approved content to TikTok. The goal is a natural-language creator workflow, beginning with original stick-figure animations.

## Status
React frontend, FastAPI backend, development sandbox and OAuth are reported working. The next milestone is authenticated video upload and status tracking. MCP, LLM integration, video generation and scheduling are planned. See [roadmap](docs/ROADMAP.md) and [architecture](docs/ARCHITECTURE.md).

## Local / Codespaces setup
Prerequisites: Node.js/npm, Python, Git. Initial Codespace had Node 24.22.2 and Python 3.14.2; use compatible versions for dependencies. A two-core Codespace is sufficient for initial API development.

From the repository root, run both existing services with:

```bash
./dev.sh
```

The script starts Vite on port 5173 and FastAPI on port 8000, forwards termination to both processes, and removes neither server's local data. Alternatively, use two terminals:

**Backend**
```bash
cd backend
python -m venv .venv # only if it does not already exist
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

**Frontend**
```bash
cd frontend
npm install
npm run dev -- --host 0.0.0.0
```

A root `dev.sh` convenience launcher is planned, not assumed to exist.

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
Expected responses: `{"status":"healthy"}` and `{"configured":true}`. Open forwarded port 5173 in a browser; confirm frontend displays healthy backend. Click Connect TikTok and authorize the sandbox target account. Confirm profile display. In-memory session storage means a backend restart may require reauthentication.

Keep port 8000 private. Port 5173 may need public access for TikTok website verification; be aware that proxied API endpoints are also exposed. Avoid unnecessary public visibility and use authenticated endpoints.

## Testing
Run:

```bash
backend/.venv/bin/python -m pytest -q tests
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
