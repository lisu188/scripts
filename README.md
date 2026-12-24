# Scripts Collection

This repository contains a variety of personal utility scripts and small
experiments written over the years.  Most of the files are quick helpers in
Python or Bash for tasks such as media processing, repository management and
system maintenance.  A few subdirectories hold more focused experiments.

## Contents

### Python scripts
- `asd.py`
- `bitcoin.py`
- `build_aircrews.py`
- `clash.py`
- `clean_tags.py`
- `concat.py`
- `correct_tags.py`
- `directory_cipher.py` – encode a directory into a Base64 text file and restore it
- `download_fractals.py`
- `export_atlassian_work.py` – export three months of Jira and Bitbucket work activity to JSON and Markdown
- `files.py`
- `flatten_subtitles.py`
- `format.py`
- `frame.py` – overlay a user-supplied watermark on an image
- `get_pi_address.py` – discover SSH-key-accessible hosts on a configured network
- `gui.py`
- `jardiff.py`
- `list_untagged.py`
- `load_signatures.py`
- `metrics.py`
- `mp3sort.py`
- `play.py`
- `plex.py`
- `run_tetris.py` – serve the offline 3D Tetris game on loopback only
- `spotify.py`
- `stock.py`
- `update.py`
- `zutil.py`

### Shell scripts
- `backup.sh`
- `build_gemrb.sh`
- `configure_fedora.sh`
- `correct.sh`
- `piconnect.sh`
- `prepare_public_history.sh` – guarded cleanup of sensitive Git history before a public release
- `reset_author.sh`
- `runjava.sh`
- `ubuntu_setup_env.sh`

### Subdirectories
- `PyNeuro/` – early neural-network experiments.
- `image_recognition/` – helper scripts for TensorFlow image recognition.

## Scoped Git backups

`backup.sh` requires Bash, Git, GNU or BSD/macOS `stat`, the exact repository
root, and at least one
repository-relative path. It previews changes without changing the real Git
index or object database, creating a commit, or contacting a remote. Preview
objects are kept in an owned temporary directory and removed on exit:

```bash
bash backup.sh --repo /path/to/backup-repo -- Documents Notes "file with spaces.txt"
```

Review the quoted file list, then explicitly apply the same scope:

```bash
bash backup.sh --repo /path/to/backup-repo --apply -- Documents Notes
bash backup.sh --repo /path/to/backup-repo --apply --push origin main -- Documents Notes
```

`--apply` creates a local timestamped commit. `--push REMOTE BRANCH` requires
`--apply` and pushes `HEAD` only to that named branch without force, extra tags or
recursive submodule pushes, even when Git configuration requests recursion.
No changes means no commit and no push. A successful push also sends any earlier
local commits needed by that branch, so review your branch history first. A push
failure keeps the local commit for inspection and a deliberate retry with Git.

Paths are literal, including spaces, leading dashes, newlines, and Git pathspec
syntax. Absolute paths and parent traversal are rejected. Use `-- .` only when
you intend to include the entire named repository. The script never changes to
`$HOME`, forces ignored files into Git, or runs garbage collection. Normal Git
ignore rules apply: already tracked files remain tracked even if a later ignore
rule matches them. Keep sensitive files untracked and ignored, and inspect the
preview before applying a backup.

Use a checked-out branch, an index with no pre-existing staged changes, and no
merge, cherry-pick, revert, rebase, sequencer or bisect operation in progress. The
script refuses a subdirectory in `--repo`, sparse-checkout worktrees, repository
or object-directory paths containing LF/CR, locked indexes, invalid scopes and
invalid push destinations. Unusual filenames inside a supported root remain
literal. It also rejects repository/index/object routing
overrides: `GIT_DIR`, `GIT_WORK_TREE`, `GIT_COMMON_DIR`, `GIT_INDEX_FILE`,
`GIT_OBJECT_DIRECTORY` and `GIT_ALTERNATE_OBJECT_DIRECTORIES`. Candidate changes
use a temporary index; staging failures and commits that leave `HEAD` unchanged
preserve the real index and do not push. Repository configuration and hooks remain
trusted: hooks run normally and can modify the candidate commit. Review and trust
them before using `--apply` or
`--push`; the explicit scope constrains staging performed by this script. Avoid
concurrent edits or Git operations while reviewing/applying a backup. The script
copies symlinks as Git symlinks and does not back up their external targets.
Index replacement preserves the original Unix mode, including a read-only index
and shared-group permissions under a restrictive umask.
Selected tracked files are refreshed even when marked assume-unchanged,
materialized skip-worktree or when `core.ignoreStat` is enabled. An absent selected
skip-worktree path is refused so an intentionally unmaterialized file cannot
become a deletion; materialize it or explicitly clear its flag in Git first.
Preview and failed commits retain the original index
flags. If interrupted after a commit updates `HEAD`, the script first installs the
matching index and then exits without pushing. This signal handling covers `INT`
and `TERM`; an uncatchable process termination or storage failure still requires
normal Git recovery.
The candidate is converted to a full index, including when the original index
still uses a shared index after `core.splitIndex` was disabled. All candidate
writes disable split-index output, so preview filenames/object IDs do not persist
in new `sharedindex.*` side files. Existing shared-index files are preserved.

Regression tests use disposable repositories and local bare remotes; they never
back up real home-directory files or contact external backup destinations:

```bash
python -m pytest -q tests/test_backup.py
```

## Atlassian work export

`export_atlassian_work.py` collects your recent work from self-hosted Jira Data Center and Bitbucket Data Center using their REST APIs and personal access tokens. The default window is the previous three calendar months.

The export includes Jira issue descriptions and fields, comments, worklogs and changelog entries, plus Bitbucket pull request descriptions, comments, review activity, commits and changed file paths. It writes JSON and a readable Markdown report to `work-export/`.

Requirements: Python 3.10+ and `requests`.

```bash
python -m pip install requests
export JIRA_URL="https://jira.example.com"
export BITBUCKET_URL="https://bitbucket.example.com"
export JIRA_TOKEN="your-jira-personal-access-token"
export BITBUCKET_TOKEN="your-bitbucket-personal-access-token"
export BB_USERNAME="your-bitbucket-username"
python export_atlassian_work.py
```

On PowerShell, set the same variables with `$env:NAME="value"` before running `python .\\export_atlassian_work.py`.

Optional identity overrides are `BB_USERNAME`, `BB_EMAIL` and `BB_DISPLAY_NAME`. `ATLASSIAN_VERIFY_TLS` defaults to `true`; do not disable certificate verification unless your internal CA setup requires it. `JIRA_JQL` can override the default Jira issue search. `OUTPUT_DIR` changes the output directory. `BB_SCAN_ALL_BRANCHES` and `BB_INCLUDE_COMMIT_CHANGES` control Bitbucket scan breadth.

The export is read-only. The generated JSON and Markdown may contain confidential issue descriptions, comments, worklogs and repository metadata. Keep the output private and do not commit it. The default `work-export/` directory is ignored by Git. Attachment binaries and full commit/PR diffs are not downloaded; commit changed-file paths are included.

## Local configuration and credentials

Install the common Python dependencies with:

```bash
python -m pip install -r requirements.txt
```

Keep personal configuration and credentials outside tracked files:

- `spotify.py`: set `SPOTIFY_ACCESS_TOKEN`, `LASTFM_API_KEY`, `LASTFM_USERNAME`, and the four `SPOTIFY_*_PLAYLIST_ID` variables before using Spotify playlist operations. The Spotify access token is short-lived; obtain it through your own OAuth flow.
- `stock.py`: copy `stock.example.json` to `stock.json` and add your own portfolio data. `stock.json` is ignored by Git. `STOCK_CONFIG` can select another local file.
- `build_aircrews.py`: copy `build_aircrews.example.json` to `build_aircrews.local.json`, set the referenced environment variables, and edit local paths. `BUILD_AIRCREWS_CONFIG` can point to another private config file.
- `get_pi_address.py` and `piconnect.sh`: set `PI_NETWORK` and optionally `PI_SSH_USER`. Access uses SSH keys or an agent; password-based SSH is not supported.
- `load_signatures.py`: set `SIGNATURES_API_URL` to your own HTTPS service endpoint. `SIGNATURES_OUTPUT_DIR` selects the local output directory.
- `play.py`: set `MUSIC_DIR` to your music library.
- `image_recognition/`: use `IMAGE_RECOGNITION_DATA_DIR` and the optional per-directory variables documented in `image_recognition/paths.py`.
- `git_log_commits_monthly.bash`: use `GIT_AUTHOR_PATTERN` to select the author and optionally `GIT_COMMIT_URL_TEMPLATE` with `{repo}` and `{sha}` placeholders.

Do not commit access tokens, API keys, personal portfolio files, local build settings, exported work data, private service URLs, or company-specific configuration. The corresponding local files and generated data directories are ignored by Git.

## Before making this repository public

The current working tree has been cleaned, but older commits and other branches may still contain previous versions of credentials, personal configuration, portfolio data, internal repository references, and unlicensed assets. **Do not change repository visibility until the history cleanup is complete.**

1. Merge the public-readiness changes and all intended pull requests.
2. Revoke/rotate the previously committed Spotify access token and Last.fm API key. Change the Raspberry Pi password or disable password authentication if the old default was ever used.
3. Install `git-filter-repo`, then create a backup mirror and a separate working mirror:

   ```bash
   git clone --mirror https://github.com/lisu188/scripts.git scripts-public-original.git
   git clone --mirror scripts-public-original.git scripts-public-clean.git
   cd scripts-public-clean.git
   ```

4. Review `prepare_public_history.sh` before running it. It rewrites every branch and tag, removes sensitive files from history, redacts known credentials and internal identifiers, and maps the repository owner's commit email to the GitHub noreply address. Run it only when all collaborators have stopped pushing:

   ```bash
   CONFIRM_HISTORY_REWRITE=YES PUSH_REWRITTEN_HISTORY=YES bash prepare_public_history.sh
   ```

5. Verify the rewritten refs and run a secret scan before changing visibility. Collaborators must re-clone after the force-push. Contact GitHub Support if old commit or pull-request views still expose removed data.

History rewriting changes commit IDs and is destructive. Keep a backup of the original mirror and do not run this against a normal working clone.

## Base64 directory archives

`directory_cipher.py` packages a directory as ZIP and writes the ZIP data as
Base64 text. It uses only Python's standard library: no installation of
`cryptography` or other runtime packages is required. The original directory
remains unchanged.

**Base64 is not encryption.** Anyone with the `.b64` file can decode it and read
its contents; do not use this format to protect confidential data.

```bash
python directory_cipher.py encode ./my-folder ./my-folder.b64
python directory_cipher.py decode ./my-folder.b64 ./my-restored-folder
```

Hidden files, nested directories, binary files and empty directories are
preserved. Symlinks and special files are rejected rather than followed.
Existing output files/directories are never overwritten. File permissions and
modification times are not restored. The ZIP is temporarily stored on disk.

**Format change:** The previous version produced AES-encrypted backups whose
contents were then Base64-encoded. Those backups cannot be decoded with the
new Base64-only version. To restore an older encrypted backup, use the
[previous script](https://github.com/lisu188/scripts/blob/9bee6003921f825ab9bd526cd0c286242f1c5ee4/directory_cipher.py)
and its password and install `cryptography` for that older version.

Run `pytest -q tests/test_directory_cipher.py` to verify round trips and
failure handling.

## License

Original repository code is licensed under the [MIT License](LICENSE). The TensorFlow-derived files in `image_recognition/` retain their Apache-2.0 license; see [LICENSE-APACHE-2.0](LICENSE-APACHE-2.0) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
