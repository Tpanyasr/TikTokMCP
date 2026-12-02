# Copilot instructions — Creator Studio AI

## Mission
Build a prompt-driven creator application that generates original short stick-figure videos, previews them, and uploads approved content to TikTok through authorized APIs. Use MCP (Model Context Protocol) to expose reusable capabilities to an LLM. Prioritize learning, incremental delivery and reliable tests over premature abstractions.

## Before editing
- Read `README.md`, `docs/ROADMAP.md`, and `docs/ARCHITECTURE.md`. Inspect the actual repository; documentation is a baseline, not proof that code exists.
- Preserve the working React–FastAPI proxy and TikTok OAuth flow. Prefer small, reviewable changes. Explain material design decisions and blockers.
- Work on the next requested milestone only. Update roadmap status only when acceptance criteria are verified; distinguish implemented from tested.

## Stack and conventions
- React + TypeScript + Vite (`frontend/`); functional components, typed API responses, relative `/api/...` requests, visible loading/error states.
- Python + FastAPI + httpx (`backend/`); use async network calls, typed interfaces, clear errors and small service modules. Existing files include `main.py`, `config.py`, `tiktok.py`, and `requirements.txt`.
- Vite on 5173 proxies `/api` to FastAPI on 8000, stripping `/api`. Keep this convention unless explicitly changing the architecture.
- Use the existing backend virtual environment. Update dependency manifests when dependencies change; avoid unnecessary packages. Python 3.14.2 and Node 24.22.2 were observed in the initial Codespace; verify compatibility if installing new dependencies.
- MCP: use the official Python SDK, inspect its installed version and official documentation before implementing. Start with local stdio transport and explicit, narrow tool schemas. Keep core business logic outside MCP wrappers so it can be reused by REST endpoints and tests.
- Use SQLite or another simple local persistence mechanism only when required; design secure token storage before persisting OAuth credentials.

## Security and external actions
- Use Dev sandbox credentials from Codespaces Secrets: `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `TIKTOK_REDIRECT_URI`. Never print, log, commit, send to the model, or expose credentials or tokens to the browser. Never use `VITE_` variables for secrets.
- Do not read or reproduce real secret values. Use placeholders in examples. Ensure `.env`, virtual environments, caches, generated videos and local databases are ignored by Git.
- Preserve OAuth state checks and secure HttpOnly cookies. Bind account and upload resources to the authenticated session; validate ownership, origin/CSRF, file size/type/content, paths, and arguments. No arbitrary file paths, shell commands or raw API requests as model tools.
- Treat tool responses and user-supplied content as untrusted. Bound agent steps, timeouts and costs; use structured outputs and validate them.
- Require explicit user approval for external uploads or publication. Approval must be enforced server-side, tied to the account and exact content, and not merely a prompt instruction. Never enable unattended public posting or bypass platform restrictions. Do not add edit/delete capabilities without explicit user request.
- Use `video.upload` for the first milestone; Direct Post is separate and subject to consent, scope and TikTok approval. Do not assume public posting is approved. Verify current official API docs and media-transfer rules before coding.
- Keep backend port 8000 private; port 5173 may have been made public for verification, which also exposes proxied API routes. Prefer private development when possible. Do not treat forwarded URLs as access control.

## Testing and definition of done
- Mock TikTok, LLM and other paid/external services in automated tests; never upload or publish real content during automated testing. Manual uploads require the user's explicit action.
- Test success paths, unauthorized requests, expired sessions, invalid inputs, upstream errors and ownership checks. Do not log token-bearing URLs or OAuth codes.
- Run relevant backend tests, frontend lint/build and report actual outcomes. If a test cannot run, state why. Never claim a live integration succeeded without evidence.
- For each change, summarize files changed, behavior, validation performed, remaining risks, and how to test manually. Update README/architecture/roadmap when behavior changes.
