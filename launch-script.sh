#!/usr/bin/env bash
# quetz-ai — start API server (if needed) + run chat-cli.
# Workspace = cwd (sent by chat-cli). Server stays up; kill: pkill -f 'uvicorn api.main:app'
set -euo pipefail

PROJ="${QUETZ_HOME:-$HOME/projects/quetz-ai}"
PORT="${QUETZ_PORT:-1991}"
export CHAT_API_URL="${CHAT_API_URL:-http://127.0.0.1:$PORT}"
LOG="${XDG_CACHE_HOME:-$HOME/.cache}/quetz-ai-server.log"

server_up() { curl -s -o /dev/null --max-time 1 "http://127.0.0.1:$PORT/openapi.json"; }

if ! server_up; then
    mkdir -p "$(dirname "$LOG")"
    (cd "$PROJ/api" && nohup uv run uvicorn api.main:app --host 127.0.0.1 --port "$PORT" --reload >>"$LOG" 2>&1 &)
    for _ in $(seq 1 40); do server_up && break; sleep 0.25; done
    server_up || { echo "quetz-ai: server failed to start (see $LOG)" >&2; exit 1; }
fi

make -s -C "$PROJ/cli" || exit 1
exec "$PROJ/cli/chat-cli" "$@"
