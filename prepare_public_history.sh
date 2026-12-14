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

cat > "$REPLACEMENTS" <<'EOF'
regex:OAUTH[[:space:]]*=[[:space:]]*(['"]).*?\1==>OAUTH = None
regex:LAST_FM_API_KEY[[:space:]]*=[[:space:]]*(['"]).*?\1==>LAST_FM_API_KEY = None
regex:[A-Za-z0-9._%+-]+@gmail\.com==>[redacted-email]
literal:raspberry==>[redacted-password]
literal:git.sabre.com==>git.example.invalid
literal:middleware.hopto.org==>example.invalid
literal:SG0946166==>[redacted-user]
literal:/home/andrz==>[redacted-home]
literal:/home/andrzejlis==>[redacted-home]
literal:C:\Users\andrz==>C:\Users\<username>
literal:C:\Users\SG0946166==>C:\Users\<username>
literal:/mnt/E03AEE473AEE1A74==>[redacted-volume]
literal:/project/aircrews==>[redacted-project-path]
literal:ACCMC==>ISSUE
EOF

{
  git log --all --format='%an%x09%ae'
  git log --all --format='%cn%x09%ce'
} | sort -u | while IFS=$'\t' read -r name email; do
  case "$name" in
    lisu188|"Andrzej Lis"|"Lis, Andrzej")
      if [[ -n "$email" && "$email" != "$NOREPLY_EMAIL" ]]; then
        printf '%s <%s> %s <%s>\n' "$name" "$NOREPLY_EMAIL" "$name" "$email"
      fi
      ;;
  esac
done > "$MAILMAP"

git filter-repo --force \
  --replace-text "$REPLACEMENTS" \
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

printf '%s\n' "History rewritten locally. Review all refs and inspect the rewritten repository before pushing."

if [[ "${PUSH_REWRITTEN_HISTORY:-}" != "YES" ]]; then
  printf '%s\n' "No remote changes were made. Set PUSH_REWRITTEN_HISTORY=YES to force-push all branches and tags."
  exit 0
fi

git remote add origin "$REMOTE_URL"
git push --force --all origin
git push --force --tags origin

printf '%s\n' "All local branches and tags were force-pushed. Collaborators must re-clone; request GitHub Support to purge cached sensitive-data views if necessary."
