#!/usr/bin/env bash
# Starts Verse Display Server, setting it up first if needed.
# Run it from a terminal or a file manager; macOS users can open init.command.
set -e
cd "$(dirname "${BASH_SOURCE[0]}")"

# Keep the window open after an error so it can be read (130 is Ctrl+C).
on_exit() {
  status=$?
  if [ "$status" -ne 0 ] && [ "$status" -ne 130 ] && [ -t 0 ]; then
    echo ""
    read -r -p "❌ Verse Display Server stopped because of the error above. Press Enter to close." || true
  fi
}
trap on_exit EXIT

echo "🚀 Starting Verse Display Server..."

VENV_PYTHON="venv/bin/python"

# Create the virtual environment if it is missing or no longer works
if ! "$VENV_PYTHON" -c "" &> /dev/null; then
  PYTHON=""
  for candidate in python3 python3.14 python3.13 python3.12 python3.11 python3.10; do
    if "$candidate" -c "import sys; sys.exit(sys.version_info < (3, 10))" &> /dev/null; then
      PYTHON="$candidate"
      break
    fi
  done
  if [ -z "$PYTHON" ]; then
    echo "❌ Python 3.10 or newer is required. Install it from https://www.python.org/downloads/ and try again."
    exit 1
  fi
  echo "📦 First run: creating virtual environment..."
  "$PYTHON" -m venv --clear venv
fi

# Install dependencies only when they change, so later starts work offline
if ! cmp -s requirements.txt venv/installed-requirements.txt; then
  echo "⬆️  Installing dependencies (needs internet)..."
  "$VENV_PYTHON" -m pip install --disable-pip-version-check -r requirements.txt
  cp requirements.txt venv/installed-requirements.txt
fi

mkdir -p tmp

export PORT="${PORT:-5050}"
export WEBSOCKET_PORT="${WEBSOCKET_PORT:-5051}"

echo ""
echo "✅ Ready!"
echo "🌐 Open http://localhost:${PORT} in your browser (WebSocket: ${WEBSOCKET_PORT})"
echo "   Keep this window open. Press Ctrl+C to stop the server."
echo ""

# Start Flask and its companion WebSocket server.
"$VENV_PYTHON" app.py
