#!/usr/bin/env bash
# Create the Python 3.12 virtual environment and install pinned dependencies.
# Usage: bash scripts/setup.sh
set -euo pipefail

cd "$(dirname "$0")/.."

PYTHON_BIN="${PYTHON_BIN:-python3.12}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  echo "ERROR: $PYTHON_BIN not found. Install it with: brew install python@3.12" >&2
  exit 1
fi

if [ ! -d .venv ]; then
  echo "Creating virtual environment in .venv"
  "$PYTHON_BIN" -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt

echo "Python: $(python --version)"
echo "DVC:    $(dvc --version)"
echo "Setup complete. Activate with: source .venv/bin/activate"
