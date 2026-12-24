#!/usr/bin/env bash
set -euo pipefail

SOURCE_DIR="${GEMRB_SOURCE_DIR:-$HOME/git/gemrb}"
BUILD_DIR="${GEMRB_BUILD_DIR:-$HOME/git/gemrb-build}"
BUILD_JOBS="${BUILD_JOBS:-5}"

[[ -d "$SOURCE_DIR/.git" ]] || {
  printf 'GemRB source repository not found: %s\n' "$SOURCE_DIR" >&2
  exit 1
}

git -C "$SOURCE_DIR" pull --ff-only
cmake -S "$SOURCE_DIR" -B "$BUILD_DIR"
cmake --build "$BUILD_DIR" --parallel "$BUILD_JOBS"
