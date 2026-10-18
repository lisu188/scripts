#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: backup.sh --repo DIR [--apply] [--push REMOTE BRANCH] -- PATH...

Preview changes to explicit repository-relative paths. Normal Git ignore rules
apply. --apply creates a local commit; --push additionally sends that new commit
to the named remote branch. No changes means no commit and no push.
EOF
}

die() { printf 'backup: %s\n' "$*" >&2; exit 1; }

repo=
apply=false
remote=
branch=
while (($#)); do
  case "$1" in
    --repo)
      (($# >= 2)) || die '--repo requires DIR'
      repo=$2; shift 2 ;;
    --apply) apply=true; shift ;;
    --push)
      (($# >= 3)) || die '--push requires REMOTE BRANCH'
      [[ -n "$2" && -n "$3" ]] || die '--push requires a nonempty REMOTE and BRANCH'
      remote=$2; branch=$3; shift 3 ;;
    --help|-h) usage; exit 0 ;;
    --) shift; break ;;
    *) die "unknown option: $1 (use -- before paths)" ;;
  esac
done
[[ -n "$repo" && $# -gt 0 ]] || { usage >&2; exit 1; }
[[ -z "$remote" || "$apply" == true ]] || die '--push requires --apply'
for variable in GIT_DIR GIT_WORK_TREE GIT_COMMON_DIR GIT_INDEX_FILE \
  GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES; do
  [[ -z "${!variable:-}" ]] || die "unset $variable before running"
done

cd -- "$repo" || die 'cannot enter the requested repository'
repo=$(pwd -P)
[[ $(git rev-parse --is-inside-work-tree) == true ]] || die 'not a Git worktree'
top=$(git rev-parse --show-toplevel)
top=$(cd -- "$top" && pwd -P)
[[ "$repo" == "$top" ]] || die '--repo must name the repository root'
git symbolic-ref --quiet HEAD >/dev/null || die 'check out a branch before backing up'

require_idle_repository() {
  local state state_path
  for state in MERGE_HEAD CHERRY_PICK_HEAD REVERT_HEAD REBASE_HEAD \
    rebase-merge rebase-apply sequencer BISECT_LOG; do
    state_path=$(git rev-parse --git-path "$state")
    [[ ! -e "$state_path" ]] || die "finish or abort the in-progress Git operation ($state) first"
  done
}
require_idle_repository

# Literal pathspecs prevent a filename such as ":(top)*" expanding the scope.
# Reject parent traversal even if it would happen to resolve within this root.
for path in "$@"; do
  [[ -n "$path" ]] || die 'empty paths are not allowed'
  checked_path=$path
  # Git for Windows also recognizes backslashes as directory separators.
  # On Unix a backslash remains an ordinary, literal filename character.
  case "${OSTYPE:-}" in
    msys*|cygwin*)
      checked_path=${path//\\//}
      case "$checked_path" in
        [[:alpha:]]:*) die 'paths must stay relative to the repository root' ;;
      esac ;;
  esac
  case "$checked_path" in
    /*|..|../*|*/../*|*/..) die 'paths must stay relative to the repository root' ;;
  esac
done
if git diff --cached --ignore-submodules=none --quiet --exit-code; then
  :
else
  status=$?
  ((status == 1)) || die 'cannot inspect the staged changes'
  die 'the index already contains staged changes; commit or unstage them first'
fi
if [[ -n "$remote" ]]; then
  git remote get-url -- "$remote" >/dev/null || die 'unknown remote'
  [[ -n "$branch" && "$branch" != -* ]] || die 'invalid destination branch'
  git check-ref-format "refs/heads/$branch" >/dev/null || die 'invalid destination branch'
fi

index=$(git rev-parse --git-path index)
candidate=
locked=false
cleanup() {
  [[ -z "$candidate" ]] || rm -f -- "$candidate" "$candidate.lock"
  [[ "$locked" != true ]] || rm -f -- "$index.lock"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
if [[ "$apply" == true ]]; then
  # Hold the normal index lock while preparing and committing a separate index.
  # A staging/commit failure leaves the user's real index untouched.
  (set -o noclobber; : > "$index.lock") 2>/dev/null || die 'the repository index is locked'
  locked=true
  # Check again after taking the lock in case another process just staged files.
  git diff --cached --ignore-submodules=none --quiet --exit-code ||
    die 'the index changed; retry after reviewing it'
fi
candidate=$(mktemp "${index}.backup.XXXXXXXX")
if [[ -f "$index" ]]; then
  cp -- "$index" "$candidate"
else
  rm -f -- "$candidate"
  GIT_INDEX_FILE="$candidate" git read-tree --empty
fi
export GIT_INDEX_FILE="$candidate"
git --literal-pathspecs add --all -- "$@"
printf 'Repository: %q\n' "$repo"
printf 'Proposed changes (Git quotes unusual filenames):\n'
git -c core.quotePath=true diff --cached --ignore-submodules=none --name-status --no-renames --no-color
if git diff --cached --ignore-submodules=none --quiet --exit-code; then
  printf 'No changes; nothing committed or pushed.\n'
  exit 0
else
  status=$?
  ((status == 1)) || die 'cannot inspect the proposed changes'
fi
if [[ "$apply" != true ]]; then
  printf 'Dry run; use --apply to create a local commit.\n'
  exit 0
fi
timestamp=$(date -u '+%Y-%m-%d %H:%M:%S UTC')
require_idle_repository
# GNU and BSD/macOS stat use different format options. Capture the original
# mode before committing; keep the owned lock writable until its bytes are set.
mode_source=$candidate
[[ ! -f "$index" ]] || mode_source=$index
index_mode=$(stat -c '%a' -- "$mode_source" 2>/dev/null) ||
  index_mode=$(stat -f '%Lp' "$mode_source" 2>/dev/null) ||
  die 'cannot read index permissions with GNU or BSD stat'
[[ "$index_mode" =~ ^[0-7]{1,4}$ ]] || die 'unexpected index permission format'
git commit -m "Backup $timestamp"
cat -- "$candidate" > "$index.lock"
chmod "$index_mode" "$index.lock"
mv -f -- "$index.lock" "$index"
locked=false
unset GIT_INDEX_FILE
if [[ -n "$remote" ]]; then
  git -c push.followTags=false push --no-follow-tags -- "$remote" "HEAD:refs/heads/$branch"
fi
