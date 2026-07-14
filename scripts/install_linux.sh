#!/usr/bin/env bash
# Installs bitcoin-node-cli into a local virtual environment on Linux/macOS.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"
VENV_DIR="$REPO_DIR/.venv"

PYTHON_BIN="${PYTHON_BIN:-python3}"

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    echo "Error: $PYTHON_BIN was not found. Install Python 3.9+ first." >&2
    exit 1
fi

echo "Creating virtual environment at $VENV_DIR ..."
"$PYTHON_BIN" -m venv "$VENV_DIR"

echo "Installing bitcoin-node-cli ..."
"$VENV_DIR/bin/pip" install --upgrade pip >/dev/null
"$VENV_DIR/bin/pip" install "$REPO_DIR"

cat <<EOF

Install complete.

Activate the environment with:
    source "$VENV_DIR/bin/activate"

Then run:
    bitcoin-node-cli

Or run it directly without activating:
    "$VENV_DIR/bin/bitcoin-node-cli"

Make sure bitcoind is already running on this machine before using it.
EOF
