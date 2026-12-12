#!/usr/bin/env bash
# Start the backend and frontend together. Ctrl+C stops both.
set -euo pipefail

cd "$(dirname "$0")"

port_in_use() { lsof -nP -iTCP:"$1" -sTCP:LISTEN >/dev/null 2>&1; }

# Use port 8000, or the next free one if it is taken.
# Exported because frontend/vite.config.js reads it for the /api proxy.
export BACKEND_PORT=8000
while port_in_use "$BACKEND_PORT"; do
  echo "Port $BACKEND_PORT is in use, trying $((BACKEND_PORT + 1))..."
  BACKEND_PORT=$((BACKEND_PORT + 1))
done

# First run only: install dependencies
if [ ! -x backend/.venv/bin/uvicorn ]; then
  echo "Installing backend dependencies..."
  python3 -m venv backend/.venv
  backend/.venv/bin/pip install -r backend/requirements.txt
fi
if [ ! -x frontend/node_modules/.bin/vite ]; then
  echo "Installing frontend dependencies..."
  (cd frontend && npm install)
fi

BACKEND_PID=""
FRONTEND_PID=""
cleanup() {
  trap - EXIT INT TERM
  echo
  echo "Stopping servers..."
  kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true
  wait 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

(cd backend && exec .venv/bin/uvicorn main:app --reload --port "$BACKEND_PORT") &
BACKEND_PID=$!
(cd frontend && exec node_modules/.bin/vite) &
FRONTEND_PID=$!

echo "Backend:  http://127.0.0.1:$BACKEND_PORT (docs at /docs)"
echo "Frontend: see the Vite URL below (usually http://localhost:5173)"
echo "Press Ctrl+C to stop both."

# If either server exits, stop the other (macOS bash 3.2 has no `wait -n`)
while kill -0 "$BACKEND_PID" 2>/dev/null && kill -0 "$FRONTEND_PID" 2>/dev/null; do
  sleep 1
done
echo "A server stopped unexpectedly. See the output above." >&2
exit 1
