#!/usr/bin/env bash
# Runs the tests on macOS and Linux, setting them up first if needed.
# Anything added is passed to pytest, for example: ./test_suite.sh -m "not browser"
set -e
cd "$(dirname "${BASH_SOURCE[0]}")"

TEST_PYTHON="venv-test/bin/python"
INSTALLED="venv-test/installed-requirements.txt"

# Create the test environment if it is missing or no longer works
if ! "$TEST_PYTHON" -c "" &> /dev/null; then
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
  echo "📦 First run: creating test environment..."
  "$PYTHON" -m venv --clear venv-test
fi

# Install dependencies only when they change, so later runs work offline
if ! cat requirements.txt requirements-test.txt | cmp -s - "$INSTALLED"; then
  echo "⬆️  Installing test dependencies (needs internet)..."
  "$TEST_PYTHON" -m pip install --disable-pip-version-check -r requirements-test.txt
  cat requirements.txt requirements-test.txt > "$INSTALLED"
fi

# Download the test browser if it is missing
"$TEST_PYTHON" -m playwright install chromium

echo "🧪 Running tests..."
exec "$TEST_PYTHON" -m pytest "$@"
