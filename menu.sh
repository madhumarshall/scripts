#!/usr/bin/env bash
# Purpose: Starts the interactive scripts menu; makes sure Python 3 and a local .venv exist first.
# How to run: bash menu.sh   (from the repo folder)   or   bash /path/to/my-scripts/menu.sh
# Alias: alias scripts-menu='bash /path/to/my-scripts/menu.sh'   (the menu can also add aliases for each script)
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="$(command -v python3 || command -v python || true)"
if [ -z "$PY" ]; then
  echo "Python 3 is not installed. Ubuntu: sudo apt update && sudo apt install -y python3 python3-venv"
  exit 1
fi
if [ ! -d "$HERE/.venv" ]; then
  echo "Creating virtual environment in $HERE/.venv ..."
  "$PY" -m venv "$HERE/.venv" || { echo "Venv failed. Ubuntu: sudo apt install -y python3-venv"; exit 1; }
fi
if [ -x "$HERE/.venv/bin/python" ]; then VPY="$HERE/.venv/bin/python"; else VPY="$HERE/.venv/Scripts/python.exe"; fi
exec "$VPY" "$HERE/menu.py"
