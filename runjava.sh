#!/usr/bin/env bash
set -euo pipefail

KRAKATAU_HOME="${KRAKATAU_HOME:-$HOME/git/Krakatau}"
PYTHON_BIN="${PYTHON_BIN:-python2}"

[[ -d "$KRAKATAU_HOME" ]] || {
  printf 'Krakatau directory not found: %s\n' "$KRAKATAU_HOME" >&2
  exit 1
}

cd "$KRAKATAU_HOME"
exec "$PYTHON_BIN" assemble.py
