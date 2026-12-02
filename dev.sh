#!/usr/bin/env bash

set -eu

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="$ROOT_DIR/backend/.venv/bin/python"
VITE="$ROOT_DIR/frontend/node_modules/.bin/vite"

if [[ ! -x "$PYTHON" || ! -x "$VITE" ]]; then
  echo "Install the backend and frontend dependencies first. See README.md." >&2
  exit 1
fi

if [[ -n "${CODESPACE_NAME:-}" && -n "${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-}" ]]; then
  BROWSER_URL="https://${CODESPACE_NAME}-5173.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}"
  printf 'Open in browser: %s\n' "$BROWSER_URL"
  printf 'TikTok sandbox callback: %s/api/auth/tiktok/callback\n' "$BROWSER_URL"
else
  printf 'Open in browser: http://localhost:5173 (local UI)\n'
  printf 'TikTok OAuth and upload require the configured HTTPS browser URL.\n'
fi

BACKEND_PID=""
FRONTEND_PID=""

cleanup() {
  if [[ -n "$FRONTEND_PID" ]] && kill -0 "$FRONTEND_PID" 2>/dev/null; then
    kill -TERM "$FRONTEND_PID" 2>/dev/null || true
  fi
  if [[ -n "$BACKEND_PID" ]] && kill -0 "$BACKEND_PID" 2>/dev/null; then
    kill -TERM "$BACKEND_PID" 2>/dev/null || true
  fi

  [[ -n "$FRONTEND_PID" ]] && wait "$FRONTEND_PID" 2>/dev/null || true
  [[ -n "$BACKEND_PID" ]] && wait "$BACKEND_PID" 2>/dev/null || true
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

cd "$ROOT_DIR/backend"
"$PYTHON" -B -m uvicorn main:app \
  --host 127.0.0.1 --port 8000 --reload --no-access-log &
BACKEND_PID=$!

cd "$ROOT_DIR/frontend"
"$VITE" &
FRONTEND_PID=$!

wait -n "$BACKEND_PID" "$FRONTEND_PID"
