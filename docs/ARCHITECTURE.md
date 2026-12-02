# Creator Studio AI — Architecture

## Current baseline (reported)
React/TypeScript/Vite frontend, FastAPI/Python backend, httpx TikTok client, Codespaces Secrets, TikTok Dev sandbox. The frontend health check and OAuth were reported working. The actual repository has not been independently inspected. Upload, MCP, LLM, rendering and durable persistence are planned, not confirmed.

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
| TikTok service | OAuth exchange, profile, future upload/status and refresh; handles HTTP details |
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
  tests/                   # Planned automated tests
  README.md
  dev.sh                   # Planned convenience script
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
The current prototype uses server-side in-memory sessions and secure HttpOnly cookies. Reloads lose sessions; token refresh and durable storage are TBD. OAuth callback uses the frontend HTTPS origin and `/api/auth/tiktok/callback` so Vite forwards it to FastAPI. Use the registered exact URI. Sandbox target account authorization is distinct from application OAuth. Do not send tokens or raw OAuth errors to the frontend or LLM. Ensure state is validated and consumed, session ownership enforced, and expiry handled. Restrict external effects with server-side approval, CSRF protection and least privilege. Codespaces port 5173 may be public for TikTok verification; its proxy exposes backend routes despite private port 8000.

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
