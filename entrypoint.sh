#!/bin/sh
set -e

mkdir -p /storage

python3 /app/server.py &
API_PID=$!

cleanup() {
  kill "$API_PID" 2>/dev/null || true
}
trap cleanup TERM INT

exec nginx -g "daemon off;"
