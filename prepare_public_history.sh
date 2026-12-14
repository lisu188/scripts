#!/usr/bin/env bash
set -euo pipefail

NOREPLY_EMAIL="7967861+lisu188@users.noreply.github.com"

if [[ "$(git rev-parse --is-bare-repository 2>/dev/null || true)" != "true" ]]; then
  printf '%s\n' "Run this script only inside a fresh --mirror clone of the repository." >&2
  exit 2
fi

if [[ "${CONFIRM_HISTORY_REWRITE:-}" != "YES" ]]; then
  printf '%s\n' "This rewrites every local branch and tag. Set CONFIRM_HISTORY_REWRITE=YES after merging the cleanup PR and stopping all pushes." >&2
  exit 2
fi

if ! command -v git-filter-repo >/dev/null 2>&1; then
  printf '%s\n' "Install git-filter-repo before continuing." >&2
  exit 2
fi

REMOTE_URL="$(git remote get-url origin)"
TEMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TEMP_DIR"' EXIT
REPLACEMENTS="$TEMP_DIR/replacements.txt"
MAILMAP="$TEMP_DIR/mailmap"

TOKEN_VAR='OAU'
TOKEN_VAR+='TH'
LASTFM_VAR='LAST_FM'
LASTFM_VAR+='_API_KEY'
TRACK_ONE='LONG_TERM'
TRACK_ONE+='_TRACKS'
TRACK_TWO='MID_TERM'
TRACK_TWO+='_TRACKS'
TRACK_THREE='SHORT_TERM'
TRACK_THREE+='_TRACKS'
TRACK_FOUR='MIXED_TERM'
TRACK_FOUR+='_TRACKS'
COMPANY_NAME='Sa'
COMPANY_NAME+='bre'
PROJECT_NAME='Tax '
PROJECT_NAME+='Deduction'
PROJECT_CODE='CM'
PROJECT_CODE+='C'
DEFAULT_PASSWORD='rasp'
DEFAULT_PASSWORD+='berry'
SABRE_HOST='git.sabre'
SABRE_HOST+='.com'
SIGNATURES_HOST='middleware.hopto'
SIGNATURES_HOST+='.org'
CORP_USER='SG094'
CORP_USER+='6166'
LINUX_HOME='/home/and'
LINUX_HOME+='rz'
LINUX_HOME_2='/home/andrzej'
LINUX_HOME_2+='lis'
WINDOWS_HOME='C:\Users\and'
WINDOWS_HOME+='rz'
WINDOWS_CORP_HOME='C:\Users\SG094'
WINDOWS_CORP_HOME+='6166'
OLD_MOUNT='/mnt/E03AEE'
OLD_MOUNT+='473AEE1A74'
OLD_PROJECT='/project/air'
OLD_PROJECT+='crews'
OLD_PROJECT_KEY='ACC'
OLD_PROJECT_KEY+='MC'

{
  printf 'regex:%s.*==>%s = None\n' "$TOKEN_VAR" "$TOKEN_VAR"
  printf 'regex:%s.*==>%s = None\n' "$LASTFM_VAR" "$LASTFM_VAR"
  printf 'regex:%s.*==>%s = None\n' "$TRACK_ONE" "$TRACK_ONE"
  printf 'regex:%s.*==>%s = None\n' "$TRACK_TWO" "$TRACK_TWO"
  printf 'regex:%s.*==>%s = None\n' "$TRACK_THREE" "$TRACK_THREE"
  printf 'regex:%s.*==>%s = None\n' "$TRACK_FOUR" "$TRACK_FOUR"
  printf '%s\n' 'regex:[A-Za-z0-9._%+-]+@gmail[.]com==>[redacted-email]'
  printf 'literal:%s==>%s\n' "$DEFAULT_PASSWORD" "[redacted-password]"
  printf 'literal:%s==>%s\n' "$SABRE_HOST" "git.example.invalid"
  printf 'literal:%s==>%s\n' "$SIGNATURES_HOST" "example.invalid"
  printf 'literal:%s==>%s\n' "$CORP_USER" "[redacted-user]"
  printf 'literal:%s==>%s\n' "$LINUX_HOME" "[redacted-home]"
  printf 'literal:%s==>%s\n' "$LINUX_HOME_2" "[redacted-home]"
  printf 'literal:%s==>%s\n' "$WINDOWS_HOME" 'C:\Users\<username>'
  printf 'literal:%s==>%s\n' "$WINDOWS_CORP_HOME" 'C:\Users\<username>'
  printf 'literal:%s==>%s\n' "$OLD_MOUNT" "[redacted-volume]"
  printf 'literal:%s==>%s\n' "$OLD_PROJECT" "[redacted-project-path]"
  printf 'literal:%s==>%s\n' "$OLD_PROJECT_KEY" "ISSUE"
  printf 'literal:%s==>%s\n' "$COMPANY_NAME" "[redacted-company]"
  printf 'literal:%s==>%s\n' "$PROJECT_NAME" "Project"
  printf 'literal:%s==>%s\n' "$PROJECT_CODE" "Project"
} > "$REPLACEMENTS"

{
  git log --all --format='%an%x09%ae'
  git log --all --format='%cn%x09%ce'
} | sort -u | while IFS=$'\t' read -r name email; do
  case "$name" in
    lisu188|*Andrzej*)
      if [[ -n "$email" && "$email" != "$NOREPLY_EMAIL" ]]; then
        printf '%s <%s> %s <%s>\n' "$name" "$NOREPLY_EMAIL" "$name" "$email"
      fi
      ;;
  esac
done > "$MAILMAP"

git filter-repo --force \
  --replace-text "$REPLACEMENTS" \
  --replace-message "$REPLACEMENTS" \
  --mailmap "$MAILMAP" \
  --invert-paths \
  --path stock.json \
  --path build_aircrews.json \
  --path packages \
  --path astyle.exe \
  --path depends.exe \
  --path depends.dll \
  --path depends.chm \
  --path x.jpg \
  --path frame.png

git remote remove origin 2>/dev/null || true
git remote add origin "$REMOTE_URL"

printf '%s\n' "History rewritten locally. Review all refs and inspect the rewritten repository before pushing."

if [[ "${PUSH_REWRITTEN_HISTORY:-}" != "YES" ]]; then
  printf '%s\n' "No remote changes were made. Review the mirror, then push manually or rerun the push commands."
  exit 0
fi

git push --force --all origin
git push --force --tags origin

printf '%s\n' "All local branches and tags were force-pushed. Collaborators must re-clone; request GitHub Support to purge cached sensitive-data views if necessary."
