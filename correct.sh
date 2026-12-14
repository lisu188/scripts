#!/usr/bin/env bash
set -euo pipefail

: "${NEW_AUTHOR_NAME:?Set NEW_AUTHOR_NAME}"
: "${NEW_AUTHOR_EMAIL:?Set NEW_AUTHOR_EMAIL}"
[[ "${CONFIRM_HISTORY_REWRITE:-}" == "YES" ]] || {
  printf '%s\n' "Set CONFIRM_HISTORY_REWRITE=YES to rewrite all local branch and tag history." >&2
  exit 2
}

git filter-branch -f --env-filter '
export GIT_COMMITTER_NAME="$NEW_AUTHOR_NAME"
export GIT_COMMITTER_EMAIL="$NEW_AUTHOR_EMAIL"
export GIT_AUTHOR_NAME="$NEW_AUTHOR_NAME"
export GIT_AUTHOR_EMAIL="$NEW_AUTHOR_EMAIL"
' --tag-name-filter cat -- --branches --tags
