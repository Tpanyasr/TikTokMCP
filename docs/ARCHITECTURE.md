# Creator Studio AI — Architecture

## Current implementation
React/TypeScript/Vite serves the frontend and FastAPI uses httpx for TikTok OAuth, inbox video transfer and status. OAuth and upload behavior are covered by mocked tests. Live sandbox upload verification, MCP, LLM integration, rendering and durable persistence remain pending.

```mermaid
flowchart TD
    U[User browser] --> F[React / Vite :5173]
    F -->|/api via Vite proxy| B[FastAPI :8000]
    B --> T[TikTok OAuth and REST API]
    B -. planned .-> A[Agent orchestrator]
    A -.-> L[LLM provider]
    A -.-> C[MCP client]
    C -. local stdio .-> M[MCP tool server]
    M -.-> S[Shared domain services]
    S -.-> T
    S -.-> R[Video / audio renderer]
    S -.-> D[Media and job storage]
    B -.-> S
```

## Components
| Component | Responsibility |
|---|---|
| Frontend | Prompt UI, profile, file selection, previews, explicit approval, status and execution trace |
| FastAPI | HTTP routing, OAuth/session authorization, validation, orchestration and API responses |
| TikTok service | OAuth exchange, profile, inbox video transfer and upload status |
| Agent orchestrator (planned) | LLM interaction, tool schemas, bounded execution loop, approval gates and tracing |
| MCP client/server (planned) | Discover and call typed tools using standard protocol; not a replacement for REST or authorization |
| Domain services (planned) | Reusable business logic shared across FastAPI and MCP |
| Renderer (planned) | Structured script to original vertical MP4; deterministic animation, audio and subtitles |
| Storage (planned) | Media IDs, account ownership, jobs, approvals and upload metadata; protected token store |

## Repository layout
```text
TikTokMCP/
  .github/copilot-instructions.md
  docs/ARCHITECTURE.md
  docs/ROADMAP.md
  frontend/
    public/                # Development legal/verification files
    src/App.tsx
    vite.config.ts
  backend/
    main.py                # FastAPI routes
    config.py              # Environment configuration
    tiktok.py              # TikTok API client
    requirements.txt
    .venv/                 # Local, ignored
  mcp_servers/             # Planned implementation
  storage/                 # Local generated media, ignored
  tests/                   # Backend regression tests
  README.md
  dev.sh                   # Development launcher
  .devcontainer/           # Codespaces port forwarding
```

## HTTP contract
Browser calls relative `/api/...`; Vite removes `/api` before forwarding to `http://127.0.0.1:8000`. Do not expose port 8000 publicly.

| Method | Backend route | Status / purpose |
|---|---|---|
| GET | `/health` | Working health check |
| GET | `/tiktok/config/status` | Credential presence only, no values |
| GET | `/auth/tiktok` | Initiate OAuth login |
| GET | `/auth/tiktok/callback` | Validate OAuth state, exchange code, retrieve profile |
| GET | `/tiktok/profile` | Return connected state/profile for current session |
| POST | `/tiktok/upload/prepare` | Authenticated MP4 validation and server-owned approval record |
| POST | `/tiktok/upload` | Consume one approved record and initiate TikTok inbox upload |
| GET | `/tiktok/upload/{publish_id}` | Status lookup with session ownership validation |
| GET | `/tiktok/uploads` | List upload records owned by the authenticated session |
| POST | `/agent/run` | Proposed bounded agent execution endpoint |

## OAuth and trust boundaries
The prototype uses in-memory sessions and secure HttpOnly cookies. Backend restarts clear sessions and approvals. The OAuth callback uses the registered frontend HTTPS origin and `/api/auth/tiktok/callback`. FastAPI verifies the OAuth state cookie before exchanging the code and clears it after successful authentication.

Codespaces forwards Vite on port 5173. FastAPI listens on loopback port 8000. Both upload POSTs require an authenticated session and its CSRF token in `X-CSRF-Token`. The frontend reads the token from the authenticated, non-cacheable profile response and keeps it in memory. OAuth creates a fresh token for each session.

FastAPI normally requires the request `Origin` to match the HTTPS OAuth callback origin. The Codespaces forwarding proxy can rewrite it to `http://localhost:5173`. FastAPI accepts that exact value only when the callback origin matches the current Codespace's forwarded origin from server environment variables, `Sec-Fetch-Site` is `same-origin`, and the `Referer` starts with the configured HTTPS origin followed by a slash. The session CSRF token remains required. [GitHub community report](https://github.com/orgs/community/discussions/147513)

Preparation stores the validated bytes and their SHA-256 digest under a session-owned approval ID. The upload route consumes that ID before calling TikTok so the same approval cannot trigger another transfer. Publish IDs and status are scoped to the originating session.

## Planned MCP contract
Start with one local stdio server exposing a small set of tools; split servers only if justified. Use explicit per-session trusted identity or isolated tool context; never use a global active account in a multi-user process. A separate MCP process cannot directly read FastAPI's in-memory session dictionary: design a shared authorized service boundary or secure per-session bridge before enabling upload tools.

| Proposed tool | Contract |
|---|---|
| `list_media()` | Return current user's available media IDs/metadata |
| `get_tiktok_profile()` | Return minimal connected profile, never credentials |
| `prepare_tiktok_upload(video_id)` | Create reviewable proposed action; no external transfer |
| `upload_approved_video(approval_id)` | Verify exact content/account/action and consume valid approval before transfer |
| `get_upload_status(publish_id)` | Verify ownership and return sanitized status |
| `generate_video(spec)` | Validate structured scene spec; return media ID and render state |

MCP exposes capabilities; the host/LLM chooses requested tools; actual permissions and execution belong to application code. Prefer deterministic workflows for rendering and known steps, use LLM reasoning for intent, script creation and flexible planning. Do not require RAG or a vector database for the MVP.

## Platform constraints and decisions
Use `video.upload` inbox/draft workflow first, with explicit approval before transfer. Use file upload rather than URL-based media fetching initially. Direct Post (`video.publish`) is a separate conditional capability; sandbox tests do not imply public publishing approval. Verify TikTok's current official developer rules, media size/chunk limits and scope eligibility when implementing. No browser-based policy bypass. No public upload/delete actions in automated tests.
