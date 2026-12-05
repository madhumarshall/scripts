#!/usr/bin/env bash
# Purpose: Install AI coding CLIs into the current user's Git Bash/Ubuntu home without sudo.
# How to run: bash shell/install_ai_clis.sh
# Usage: Add --dry-run, --tool codex, or --tool status.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
PYTHON="$(command -v python3 || command -v python || true)"
if [[ -z "$PYTHON" ]]; then
  echo "Python 3 is required. Install it for your user or use PowerShell on Windows." >&2
  exit 1
fi
exec "$PYTHON" "$ROOT/python/install_ai_clis.py" "$@"
