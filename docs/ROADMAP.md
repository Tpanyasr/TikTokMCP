# Creator Studio AI — Roadmap

Status includes reported sandbox setup and verified repository behavior. Live sandbox upload is tracked separately from mocked tests.

## Goal
From a natural-language prompt, create an original vertical stick-figure video with narration/subtitles and metadata, preview it, and upload it to an authorized TikTok account with the required user approval. Learn MCP and AI agent engineering along the way. Full unattended public posting is not a guaranteed deliverable.

## Done
- [x] Define project goal and initial stack (React/TypeScript/Vite, FastAPI/Python, MCP).
- [x] Register Creator Studio AI in TikTok for Developers.
- [x] Create Dev sandbox; configure Login Kit and Content Posting API.
- [x] Add the intended TikTok account as sandbox target user.
- [x] Create GitHub repository `TikTokMCP` and launch Codespace.
- [x] Scaffold React frontend and run it on port 5173.
- [x] Set up Python virtual environment and FastAPI on port 8000.
- [x] Configure Vite `/api` proxy and verify health endpoint from frontend.
- [x] Create development terms/privacy pages and save sandbox configuration.
- [x] Configure Codespaces environment variables; backend config check succeeded.
- [x] Implement OAuth flow; user reported authentication working.
- [x] Add authenticated TikTok inbox upload preparation, server-owned explicit approval, session upload records and status tracking (automated implementation verified).

## TBD — next milestone: video upload
- [ ] Confirm exposed production secret was rotated; use only Dev credentials.
- [ ] Confirm unnecessary `video.manage` permission removed; keep permissions minimal.
- [x] Verify actual existing repository code and profile retrieval behavior.
- [x] Add multipart dependency; implement authenticated MP4 upload using TikTok inbox upload API (`video.upload`).
- [x] Validate upload size/type/content and current TikTok chunk requirements. Use a conservative single-chunk limit for MVP; do not assume decimal 64 MB is the API limit.
- [x] Track publish IDs per authenticated session; add status endpoint with ownership checks.
- [x] Add React video selection, preview, explicit upload approval and status/error UI.
- [x] Mock external requests in tests; run frontend lint/build and backend tests.
- [x] Remove duplicate upload routes and add regression coverage for HTTPS origin validation, OAuth sessions and one-time approval.
- [ ] User manually tests an original small MP4 in sandbox and confirms upload/inbox status.

**Acceptance:** An authorized user can explicitly upload a selected video and inspect its processing status. Draft upload is not public publishing. No credentials exposed and no unauthorized access to upload records.

## TBD — development and security foundation
- [x] Add root `dev.sh` to start both servers, handle cleanup/signals and use existing venv; document usage.
- [x] Configure frontend-only Codespaces port forwarding and print the HTTPS browser and callback URLs at startup.
- [x] Confirm `.gitignore` excludes secrets, virtual environments, generated media and local database files.
- [ ] Add logout/disconnection, session expiry cleanup, one-time OAuth state handling, token refresh and secure persistent token storage before durable automation.
- [ ] Review public forwarded port exposure, API authorization, CSRF and rate limits.

## TBD — MCP integration
- [ ] Install compatible official MCP SDK; add narrow tools for listing approved media, account status, uploading approved videos and checking status.
- [ ] Test with MCP Inspector and mocked service clients.
- [ ] Implement MCP client in backend using stdio initially.
- [ ] Pass authenticated account context outside model-controlled arguments; never expose tokens to the model.
- [ ] Define approval records bound to account, content and action; prevent repeated uploads.

**Acceptance:** MCP client discovers tools and executes authorized test calls with predictable structured results.

## TBD — LLM and prompt interface
- [ ] Select model/provider and configure server-side API secret and usage limits.
- [ ] Implement bounded tool-calling loop with validation, trace, timeouts and errors.
- [ ] Add React prompt interface, tool execution history and confirmation UI.
- [ ] Test natural-language selection of tools and refusal of unauthorized actions.

**Acceptance:** A prompt selects the correct MCP tool; external side effects occur only after explicit approval.

## TBD — video generation
- [ ] Generate structured scripts and scene descriptions.
- [ ] Build deterministic stick-figure renderer (evaluate Python/FFmpeg or Blender).
- [ ] Add narration, synchronized subtitles, and vertical MP4 composition.
- [ ] Validate format, duration, resolution and audio; generate caption/hashtags.
- [ ] Store media with IDs and safe paths; add preview and manual editing/review.

**Acceptance:** One prompt generates an original playable vertical video without external publication.

## TBD — end-to-end workflow
- [ ] Combine script, render, caption, validation, review, upload and status steps.
- [ ] Persist job state and implement safe retries/idempotency, cost tracking and cancellation.
- [ ] Add scheduling for content preparation; publishing requires compliant authorization and approval.
- [ ] Evaluate reliability with representative synthetic prompts and media.

## TBD — production readiness
- [ ] Verify TikTok eligibility, current API rules, required scopes and audit requirements before committing to publishing features.
- [ ] Choose durable hosting/domain and secure secret/token storage; Codespaces is development-only.
- [ ] Update actual privacy/terms, retention, deletion, contact and AI-provider disclosure.
- [ ] Record real sandbox integration demo; submit for review only when ready and eligible.
- [ ] Evaluate Direct Post separately. Personal-use upload utilities may not qualify; retain draft/manual publishing workflow if approval is unavailable.

## Definition of done
Working, tested prompt-to-original-video workflow; authenticated MCP tools; preview and explicit approval; authorized TikTok draft upload and status tracking; secure credentials and documented limitations. Public Direct Post is conditional, not assumed.
