#!/usr/bin/env bash
# Purpose: Browse any directory and register Bash aliases for scripts or programs.
# How to run: bash /path/to/my-scripts/shell/aliasAnyProgramOrScipt.sh
# Alias: alias-any='bash "$SCRIPTS_HOME/shell/aliasAnyProgramOrScipt.sh"'
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ -x "$ROOT/.venv/bin/python" ]]; then
  PY="$ROOT/.venv/bin/python"
elif [[ -x "$ROOT/.venv/Scripts/python.exe" ]]; then
  PY="$ROOT/.venv/Scripts/python.exe"
else
  PY=""
  for candidate in python3 python; do
    if command -v "$candidate" >/dev/null && "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
      PY="$(command -v "$candidate")"
      break
    fi
  done
  if [[ -z "$PY" ]]; then
    echo "Python 3.10+ is required; a virtual environment cannot install Python itself." >&2
    echo "Ubuntu: sudo apt install python3 python3-venv" >&2
    echo "Windows: install Python, then reopen Git Bash." >&2
    exit 1
  fi
  echo "Create/repair environment: $PY -m venv \"$ROOT/.venv\""
  "$PY" -m venv "$ROOT/.venv" || {
    echo "Environment creation failed. Ubuntu may need python3-venv." >&2
    exit 1
  }
  if [[ -x "$ROOT/.venv/bin/python" ]]; then
    PY="$ROOT/.venv/bin/python"
  elif [[ -x "$ROOT/.venv/Scripts/python.exe" ]]; then
    PY="$ROOT/.venv/Scripts/python.exe"
  else
    echo "No usable interpreter after environment creation." >&2
    exit 1
  fi
fi
exec "$PY" "$ROOT/python/aliasAnyProgramOrScipt.py" "$@"
