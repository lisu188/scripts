#!/usr/bin/env bash
set -euo pipefail

usage() {
  printf '%s\n'     "Usage: $(basename "$0") YYYY-MM [--all-branches] [--all-repos]"     "Generate a monthly summary of commits authored by the configured Git author."     "Set GIT_AUTHOR_PATTERN to override the author filter."     "Optionally set GIT_COMMIT_URL_TEMPLATE using {repo} and {sha} placeholders."
}

if (($# < 1)); then
  usage
  exit 2
fi

INPUT_MONTH="$1"
shift

if [[ ! "$INPUT_MONTH" =~ ^[0-9]{4}-(0[1-9]|1[0-2])$ ]]; then
  usage
  exit 2
fi

ALL_BRANCHES=()
ALL_REPOS=0

while (($#)); do
  case "$1" in
    --all-branches) ALL_BRANCHES=(--all) ;;
    --all-repos) ALL_REPOS=1 ;;
    *) printf 'ERROR: unrecognized option %s\n' "$1" >&2; exit 2 ;;
  esac
  shift
done

YEAR="${INPUT_MONTH%-*}"
MONTH="${INPUT_MONTH#*-}"
LAST_DAY="$(date -d "$YEAR-$MONTH-01 +1 month -1 day" +%d)"
AUTHOR_PATTERN="${GIT_AUTHOR_PATTERN:-$(git config --get user.name || true)}"
COMMIT_URL_TEMPLATE="${GIT_COMMIT_URL_TEMPLATE:-}"

if [[ -z "$AUTHOR_PATTERN" ]]; then
  printf '%s\n' "Set GIT_AUTHOR_PATTERN or configure git user.name." >&2
  exit 2
fi

log_commits_from_repo() {
  local repo="$1"
  git -C "$repo" log "${ALL_BRANCHES[@]}" \
    --since="$YEAR-$MONTH-01 00:00:00" \
    --until="$YEAR-$MONTH-$LAST_DAY 23:59:59" \
    --author="$AUTHOR_PATTERN" \
    --format='%H%x09%s' |
    while IFS=$'\t' read -r sha subject; do
      [[ -n "$sha" ]] || continue
      printf '* %s\n' "$subject"
      if [[ -n "$COMMIT_URL_TEMPLATE" ]]; then
        local url="$COMMIT_URL_TEMPLATE"
        url="${url//\{repo\}/$(basename "$repo")}"
        url="${url//\{sha\}/$sha}"
        printf '** %s\n' "$url"
      fi
    done
}

if ((ALL_REPOS)); then
  printf '%s\n' "Development work"
  while IFS= read -r -d '' directory; do
    if git -C "$directory" rev-parse --show-toplevel >/dev/null 2>&1; then
      log_commits_from_repo "$directory"
    fi
  done < <(find . -mindepth 1 -maxdepth 1 -type d -print0)
else
  REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || {
    printf '%s\n' "Not inside a Git repository." >&2
    usage
    exit 1
  }
  printf '%s\n' "Development work"
  log_commits_from_repo "$REPO_ROOT"
fi
