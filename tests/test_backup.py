"""Exercise backup.sh only against disposable repositories and local remotes."""

import os
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import tempfile
import time
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "backup.sh"
GIT_BASH = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Git/bin/bash.exe"
BASH = str(GIT_BASH) if os.name == "nt" and GIT_BASH.exists() else shutil.which("bash")


@unittest.skipUnless(BASH and shutil.which("git"), "Bash and Git are required")
class BackupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="backup-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repository with spaces"
        self.home = self.root / "private home"
        self.repo.mkdir()
        self.home.mkdir()
        (self.home / "private.txt").write_text("must stay outside backup\n")
        self.env = os.environ.copy()
        for name in list(self.env):
            if name.startswith("GIT_"):
                del self.env[name]
        self.env.update(
            HOME=str(self.home),
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_CONFIG_NOSYSTEM="1",
            GIT_TERMINAL_PROMPT="0",
        )
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Backup Test")
        self.git("config", "user.email", "backup-test@example.invalid")
        (self.repo / ".gitignore").write_text("*.secret\n")
        (self.repo / "tracked.txt").write_text("baseline\n")
        self.git("add", ".")
        self.git("commit", "-m", "Initial fixture")
        self.initial = self.git("rev-parse", "HEAD").stdout.strip()

    def git(self, *args, cwd=None, check=True):
        return subprocess.run(
            ["git", *args],
            cwd=cwd or self.repo,
            env=self.env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=check,
        )

    def backup(self, *args, explicit_repo=True, restrictive_umask=False, start=False):
        command = [BASH, "--noprofile", "--norc", SCRIPT.as_posix()]
        if explicit_repo:
            command += ["--repo", self.repo.as_posix()]
        if restrictive_umask:
            command = [
                BASH,
                "--noprofile",
                "--norc",
                "-c",
                'umask 077; exec "$@"',
                "backup-mode-test",
                *command,
            ]
        run = subprocess.Popen if start else subprocess.run
        return run(
            [*command, *args],
            cwd=self.home,
            env=self.env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

    def assert_unchanged(self):
        self.assertEqual(self.git("rev-parse", "HEAD").stdout.strip(), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only").stdout, b"")
        self.assertFalse((self.repo / ".git/index.lock").exists())
        self.assertEqual(list((self.repo / ".git").glob("index.backup*")), [])
        self.assertEqual(
            list((self.repo / ".git").glob("backup-preview-objects.*")), []
        )

    def make_changes(self):
        (self.repo / "selected").mkdir()
        (self.repo / "selected/file with spaces.txt").write_text("selected\n")
        (self.repo / "selected/password.secret").write_text("ignored\n")
        (self.repo / "outside.txt").write_text("out of scope\n")
        (self.repo / "tracked.txt").write_text("out of scope modification\n")

    def test_dry_run_previews_without_changing_index_or_committing(self):
        self.make_changes()
        result = self.backup("--", "selected")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b"selected/file with spaces.txt", result.stdout)
        self.assertNotIn(b"password.secret", result.stdout)
        self.assertNotIn(b"outside.txt", result.stdout)
        self.assertNotIn(b"private.txt", result.stdout)
        self.assert_unchanged()

    def test_declined_preview_does_not_persist_file_contents_as_git_objects(self):
        selected = self.repo / "preview-only.bin"
        selected.write_bytes(b"PREVIEW_ONLY_FIXTURE_" + os.urandom(48))
        oid = self.git("hash-object", "preview-only.bin").stdout.strip().decode()
        self.assertNotEqual(self.git("cat-file", "-e", oid, check=False).returncode, 0)
        result = self.backup("--", "preview-only.bin")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b"preview-only.bin", result.stdout)
        self.assertNotEqual(self.git("cat-file", "-e", oid, check=False).returncode, 0)
        self.assert_unchanged()

    def test_split_index_with_enabled_config_keeps_shared_files_private(self):
        self.assert_split_index_isolation(config_enabled=True)

    def test_existing_split_index_with_disabled_config_keeps_shared_files_private(self):
        self.assert_split_index_isolation(config_enabled=False)

    def assert_split_index_isolation(self, config_enabled):
        self.git("update-index", "--split-index")
        self.git("config", "core.splitIndex", str(config_enabled).lower())
        # Config=false hides the extension from ordinary rev-parse; inspect the
        # actual on-disk split index with explicit interpretation enabled.
        shared_path = (
            self.git("-c", "core.splitIndex=true", "rev-parse", "--shared-index-path")
            .stdout.strip()
            .decode()
        )
        self.make_changes()
        original_index = (self.repo / ".git/index").read_bytes()

        def shared_files():
            return {
                path.name: path.read_bytes()
                for path in (self.repo / ".git").glob("sharedindex.*")
            }

        original_shared = shared_files()
        self.assertTrue(original_shared)
        self.assertIn(Path(shared_path).name, original_shared)
        result = self.backup("--", "selected")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b"selected/file with spaces.txt", result.stdout)
        self.assertEqual((self.repo / ".git/index").read_bytes(), original_index)
        self.assertEqual(shared_files(), original_shared)
        self.assert_unchanged()

        hook = self.repo / ".git/hooks/pre-commit"
        hook.write_bytes(b"#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        result = self.backup("--apply", "--", "selected")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.repo / ".git/index").read_bytes(), original_index)
        self.assertEqual(shared_files(), original_shared)
        self.assert_unchanged()
        hook.unlink()

        result = self.backup("--apply", "--", "selected")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(shared_files(), original_shared)
        active_shared = (
            self.git("-c", "core.splitIndex=true", "rev-parse", "--shared-index-path")
            .stdout.strip()
            .decode()
        )
        # A full index under config=true reports an all-zero sentinel path,
        # rather than an empty string. It must not reference any shared file.
        self.assertNotIn(Path(active_shared).name, original_shared)
        self.assertEqual(
            self.git("diff", "--name-only", self.initial, "HEAD").stdout,
            b"selected/file with spaces.txt\n",
        )

    def test_sparse_checkout_is_refused_before_staging(self):
        (self.repo / "outside-cone").mkdir()
        selected = self.repo / "outside-cone/tracked.txt"
        selected.write_bytes(b"original outside-cone fixture\n")
        self.git("add", "outside-cone/tracked.txt")
        self.git("commit", "-m", "Track sparse fixture")
        self.initial = self.git("rev-parse", "HEAD").stdout.strip()
        remote = self.make_remote()
        self.git("sparse-checkout", "init", "--cone")
        self.git("sparse-checkout", "set", "inside-cone")
        self.assertFalse(selected.exists())
        selected.parent.mkdir(exist_ok=True)
        selected.write_bytes(b"materialized changed outside-cone fixture\n")
        original_index = (self.repo / ".git/index").read_bytes()
        oid = (
            self.git("hash-object", "outside-cone/tracked.txt").stdout.strip().decode()
        )
        for options in ((), ("--apply", "--push", "backup", "main")):
            result = self.backup(*options, "--", "outside-cone/tracked.txt")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"sparse-checkout worktrees are not supported", result.stderr)
            self.assertEqual((self.repo / ".git/index").read_bytes(), original_index)
            self.assertNotEqual(
                self.git("cat-file", "-e", oid, check=False).returncode, 0
            )
            self.assert_unchanged()
            self.assertEqual(
                self.git("rev-parse", "main", cwd=remote).stdout.strip(), self.initial
            )

    @unittest.skipIf(os.name == "nt", "Unix permits LF/CR in directory names")
    def test_repository_line_break_paths_are_refused_before_staging(self):
        (self.repo / "preview-only.bin").write_bytes(os.urandom(48))
        oid = self.git("hash-object", "preview-only.bin").stdout.strip().decode()
        original = self.repo
        original_index = (self.repo / ".git/index").read_bytes()
        for newline in ("\n", "\r"):
            renamed = self.root / f"repository{newline}with line break"
            original.rename(renamed)
            self.repo = renamed
            try:
                for options in ((), ("--apply",)):
                    result = self.backup(*options, "--", "preview-only.bin")
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(b"paths must not contain LF or CR", result.stderr)
                    self.assertEqual(
                        (self.repo / ".git/index").read_bytes(), original_index
                    )
                    self.assertNotEqual(
                        self.git("cat-file", "-e", oid, check=False).returncode, 0
                    )
                    self.assert_unchanged()
            finally:
                renamed.rename(original)
                self.repo = original

    def test_assume_unchanged_file_is_previewed_and_committed(self):
        self.git("update-index", "--assume-unchanged", "--", "tracked.txt")
        original_index = (self.repo / ".git/index").read_bytes()
        (self.repo / "tracked.txt").write_bytes(b"selected changed bytes\n")
        result = self.backup("--", "tracked.txt")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b"tracked.txt", result.stdout)
        self.assertEqual((self.repo / ".git/index").read_bytes(), original_index)
        result = self.backup("--apply", "--", "tracked.txt")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.git("show", "HEAD:tracked.txt").stdout, b"selected changed bytes\n"
        )

    def test_ignore_stat_does_not_omit_selected_changes(self):
        self.git("config", "core.ignoreStat", "true")
        self.git("update-index", "--assume-unchanged", "--", "tracked.txt")
        (self.repo / "tracked.txt").write_bytes(b"selected ignoreStat change\n")
        result = self.backup("--apply", "--", "tracked.txt")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.git("show", "HEAD:tracked.txt").stdout, b"selected ignoreStat change\n"
        )

    def test_materialized_skip_worktree_preserves_real_flags_until_commit(self):
        self.assert_materialized_skipped_file(assume_unchanged=False)

    def test_materialized_file_with_both_git_flags_is_committed(self):
        self.assert_materialized_skipped_file(assume_unchanged=True)

    def assert_materialized_skipped_file(self, assume_unchanged):
        self.git("update-index", "--skip-worktree", "--", "tracked.txt")
        if assume_unchanged:
            self.git("update-index", "--assume-unchanged", "--", "tracked.txt")
            self.assertTrue(
                self.git("ls-files", "-v", "--", "tracked.txt").stdout.startswith(b"s ")
            )
        # The script uses -t, whose skip tag stays uppercase with either flag.
        self.assertTrue(
            self.git("ls-files", "-t", "--", "tracked.txt").stdout.startswith(b"S ")
        )
        original_index = (self.repo / ".git/index").read_bytes()
        (self.repo / "tracked.txt").write_bytes(b"changed materialized skipped file\n")
        result = self.backup("--", "tracked.txt")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b"tracked.txt", result.stdout)
        self.assertEqual((self.repo / ".git/index").read_bytes(), original_index)
        self.assert_unchanged()
        hook = self.repo / ".git/hooks/pre-commit"
        hook.write_bytes(b"#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        result = self.backup("--apply", "--", "tracked.txt")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.repo / ".git/index").read_bytes(), original_index)
        self.assert_unchanged()
        hook.unlink()
        result = self.backup("--apply", "--", "tracked.txt")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.git("show", "HEAD:tracked.txt").stdout,
            b"changed materialized skipped file\n",
        )

    def test_absent_skipped_file_in_selected_directory_is_not_deleted(self):
        self.assert_absent_skipped_file(assume_unchanged=False)

    def test_absent_file_with_both_git_flags_is_not_deleted(self):
        self.assert_absent_skipped_file(assume_unchanged=True)

    def assert_absent_skipped_file(self, assume_unchanged):
        (self.repo / "selected").mkdir()
        absent = self.repo / "selected/unmaterialized.txt"
        absent.write_bytes(b"tracked bytes must not be deleted\n")
        (self.repo / "selected/materialized.txt").write_bytes(b"before\n")
        self.git("add", "selected")
        self.git("commit", "-m", "Track materialization fixture")
        self.initial = self.git("rev-parse", "HEAD").stdout.strip()
        self.git("config", "core.sparseCheckout", "false")
        self.git("update-index", "--skip-worktree", "--", "selected/unmaterialized.txt")
        if assume_unchanged:
            self.git(
                "update-index",
                "--assume-unchanged",
                "--",
                "selected/unmaterialized.txt",
            )
            self.assertTrue(
                self.git(
                    "ls-files", "-v", "--", "selected/unmaterialized.txt"
                ).stdout.startswith(b"s ")
            )
        self.assertTrue(
            self.git(
                "ls-files", "-t", "--", "selected/unmaterialized.txt"
            ).stdout.startswith(b"S ")
        )
        absent.unlink()
        (self.repo / "selected/materialized.txt").write_bytes(
            b"changed selected content\n"
        )
        original_index = (self.repo / ".git/index").read_bytes()
        for options in ((), ("--apply",)):
            result = self.backup(*options, "--", "selected")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"skip-worktree paths must be materialized", result.stderr)
            self.assertEqual((self.repo / ".git/index").read_bytes(), original_index)
            self.assert_unchanged()
            self.assertEqual(
                self.git("show", "HEAD:selected/unmaterialized.txt").stdout,
                b"tracked bytes must not be deleted\n",
            )

    def test_failed_commit_preserves_real_assume_unchanged_flags(self):
        self.git("update-index", "--assume-unchanged", "--", "tracked.txt")
        original_index = (self.repo / ".git/index").read_bytes()
        (self.repo / "tracked.txt").write_text("selected change with failing hook\n")
        hook = self.repo / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        result = self.backup("--apply", "--", "tracked.txt")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.git("rev-parse", "HEAD").stdout.strip(), self.initial)
        self.assertEqual((self.repo / ".git/index").read_bytes(), original_index)

    @unittest.skipIf(os.name == "nt", "Unix newline and colon filenames")
    def test_assume_unchanged_paths_use_literal_nul_delimited_names(self):
        names = ["tracked with spaces.txt", "line\nbreak.txt", ":(top)*"]
        for name in names:
            (self.repo / name).write_text("before\n")
        self.git("--literal-pathspecs", "add", "--", *names)
        self.git("commit", "-m", "Add literal tracked fixtures")
        before = self.git("rev-parse", "HEAD").stdout.strip().decode()
        self.git("update-index", "--assume-unchanged", "--", *names)
        for name in names:
            (self.repo / name).write_text("after\n")
        result = self.backup("--apply", "--", *names)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            set(
                self.git("diff", "--name-only", "-z", before, "HEAD").stdout.split(
                    b"\0"
                )[:-1]
            ),
            {name.encode() for name in names},
        )

    @unittest.skipIf(os.name == "nt", "POSIX signal delivery to the Bash process")
    def test_term_after_head_update_reconciles_index_and_does_not_push(self):
        remote = self.make_remote()
        self.make_changes()
        ready = self.root / "post-commit.ready"
        release = self.root / "post-commit.release"
        self.env["BACKUP_TEST_HOOK_READY"] = str(ready)
        self.env["BACKUP_TEST_HOOK_RELEASE"] = str(release)
        hook = self.repo / ".git/hooks/post-commit"
        hook.write_text(
            '#!/bin/sh\nprintf ready > "$BACKUP_TEST_HOOK_READY"\n'
            'while [ ! -f "$BACKUP_TEST_HOOK_RELEASE" ]; do sleep 0.01; done\n'
        )
        hook.chmod(0o755)
        process = self.backup(
            "--apply", "--push", "backup", "main", "--", "selected", start=True
        )
        try:
            deadline = time.monotonic() + 10
            while (
                not ready.exists()
                and process.poll() is None
                and time.monotonic() < deadline
            ):
                time.sleep(0.01)
            self.assertTrue(
                ready.exists(),
                "post-commit hook did not reach its deterministic barrier",
            )
            self.assertNotEqual(
                self.git("rev-parse", "HEAD").stdout.strip(), self.initial
            )
            os.kill(process.pid, signal.SIGTERM)
            release.touch()
            stdout, stderr = process.communicate(timeout=10)
            self.assertEqual(process.returncode, 143, stdout + stderr)
            self.assertEqual(self.git("diff", "--cached", "--name-only").stdout, b"")
            self.assertEqual(
                self.git("rev-parse", "main", cwd=remote).stdout.strip(), self.initial
            )
            self.assertFalse((self.repo / ".git/index.lock").exists())
            self.assertEqual(list((self.repo / ".git").glob("index.backup*")), [])
        finally:
            release.touch()
            if process.poll() is None:
                process.kill()
                process.communicate(timeout=10)

    def test_apply_commits_only_selected_paths_and_honors_ignores(self):
        self.make_changes()
        result = self.backup("--apply", "--", "selected")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.git("diff", "--name-only", self.initial, "HEAD").stdout,
            b"selected/file with spaces.txt\n",
        )
        self.assertEqual(self.git("diff", "--cached", "--name-only").stdout, b"")
        self.assertIn(b"tracked.txt", self.git("diff", "--name-only").stdout)

    @unittest.skipIf(os.name == "nt", "Unix shared repository file permissions")
    def test_existing_shared_index_mode_survives_restrictive_umask(self):
        self.git("init", "--shared=group")
        index = self.repo / ".git/index"
        index.chmod(0o660)
        (self.repo / "tracked.txt").write_text("selected change\n")
        result = self.backup("--apply", "--", "tracked.txt", restrictive_umask=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(stat.S_IMODE(index.stat().st_mode), 0o660)
        self.assertEqual(self.git("diff", "--cached", "--name-only").stdout, b"")

    @unittest.skipIf(os.name == "nt", "Unix shared repository file permissions")
    def test_first_shared_index_uses_git_mode_under_restrictive_umask(self):
        self.repo = self.root / "unborn shared repository"
        self.repo.mkdir()
        self.git("init", "--shared=group", "-b", "main")
        self.git("config", "user.name", "Backup Test")
        self.git("config", "user.email", "backup-test@example.invalid")
        index = self.repo / ".git/index"
        self.assertFalse(index.exists())
        (self.repo / "selected.txt").write_text("first backup\n")
        result = self.backup("--apply", "--", "selected.txt", restrictive_umask=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(stat.S_IMODE(index.stat().st_mode), 0o660)
        self.assertEqual(self.git("diff", "--cached", "--name-only").stdout, b"")

    @unittest.skipIf(os.name == "nt", "Unix read-only index permissions")
    def test_read_only_index_is_populated_before_restoring_its_mode(self):
        index = self.repo / ".git/index"
        index.chmod(0o400)
        (self.repo / "tracked.txt").write_text("selected change\n")
        result = self.backup("--apply", "--", "tracked.txt", restrictive_umask=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(stat.S_IMODE(index.stat().st_mode), 0o400)
        self.assertNotEqual(self.git("rev-parse", "HEAD").stdout.strip(), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only").stdout, b"")

    def test_clean_index_merge_is_not_completed_or_pushed(self):
        remote = self.make_remote()
        self.git("checkout", "-b", "unrelated-history")
        (self.repo / "unrelated.txt").write_text("unrelated ancestry\n")
        self.git("add", "unrelated.txt")
        self.git("commit", "-m", "Unrelated branch change")
        self.git("checkout", "main")
        self.git("merge", "--strategy=ours", "--no-commit", "unrelated-history")
        self.assertEqual(self.git("diff", "--cached", "--name-only").stdout, b"")
        self.make_changes()
        result = self.backup("--apply", "--push", "backup", "main", "--", "selected")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"MERGE_HEAD", result.stderr)
        self.assert_unchanged()
        self.assertEqual(
            self.git("rev-parse", "main", cwd=remote).stdout.strip(), self.initial
        )

    def test_other_in_progress_commit_operations_are_refused(self):
        self.make_changes()
        for name in (
            "CHERRY_PICK_HEAD",
            "REVERT_HEAD",
            "REBASE_HEAD",
            "rebase-merge",
            "rebase-apply",
            "sequencer",
            "BISECT_LOG",
        ):
            with self.subTest(operation=name):
                path = self.repo / ".git" / name
                if name in ("rebase-merge", "rebase-apply", "sequencer"):
                    path.mkdir()
                else:
                    path.write_bytes(self.initial + b"\n")
                try:
                    result = self.backup("--apply", "--", "selected")
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(name.encode(), result.stderr)
                    self.assert_unchanged()
                finally:
                    if path.is_dir():
                        path.rmdir()
                    else:
                        path.unlink()

    def test_missing_repo_or_scope_and_subdirectory_root_are_rejected(self):
        self.assertNotEqual(self.backup("--", ".", explicit_repo=False).returncode, 0)
        self.assertNotEqual(self.backup("--apply").returncode, 0)
        (self.repo / "child").mkdir()
        result = self.backup(
            "--repo",
            (self.repo / "child").as_posix(),
            "--apply",
            "--",
            ".",
            explicit_repo=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assert_unchanged()

    def test_invalid_scope_never_partially_stages_or_commits(self):
        self.make_changes()
        for invalid in (
            "missing",
            "../private home",
            "selected/../../private home",
            ":(top)*",
        ):
            with self.subTest(invalid=invalid):
                self.assertNotEqual(
                    self.backup("--apply", "--", "selected", invalid).returncode, 0
                )
                self.assert_unchanged()

    @unittest.skipUnless(os.name == "nt", "Windows path separators")
    def test_windows_absolute_and_backslash_parent_paths_are_rejected(self):
        self.make_changes()
        for path in (
            "..\\private home\\private.txt",
            "C:relative",
            "\\\\server\\share",
        ):
            with self.subTest(path=path):
                self.assertNotEqual(self.backup("--apply", "--", path).returncode, 0)
                self.assert_unchanged()

    def test_repository_routing_environment_overrides_are_rejected(self):
        self.make_changes()
        for name in (
            "GIT_DIR",
            "GIT_WORK_TREE",
            "GIT_COMMON_DIR",
            "GIT_INDEX_FILE",
            "GIT_OBJECT_DIRECTORY",
            "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        ):
            with self.subTest(name=name):
                self.env[name] = str(self.root / "unintended repository")
                try:
                    result = self.backup("--apply", "--", "selected")
                finally:
                    del self.env[name]
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(name.encode(), result.stderr)
                self.assert_unchanged()

    def test_preexisting_staged_changes_are_preserved_and_rejected(self):
        self.make_changes()
        self.git("add", "tracked.txt")
        before = self.git("diff", "--cached", "--binary").stdout
        result = self.backup("--apply", "--", "selected")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.git("diff", "--cached", "--binary").stdout, before)
        self.assertEqual(self.git("rev-parse", "HEAD").stdout.strip(), self.initial)

    def test_replacement_refs_cannot_hide_preexisting_staged_changes(self):
        self.make_changes()
        self.git("add", "tracked.txt")
        replacement_tree = self.git("write-tree").stdout.strip().decode()
        replacement = (
            self.git("commit-tree", replacement_tree, "-m", "Replacement fixture")
            .stdout.strip()
            .decode()
        )
        self.git("replace", self.initial.decode(), replacement)
        self.assertEqual(
            self.git("diff", "--cached", "--quiet", check=False).returncode, 0
        )
        original_index = (self.repo / ".git/index").read_bytes()
        for options in ((), ("--apply",)):
            with self.subTest(options=options):
                result = self.backup(*options, "--", "selected")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b"index already contains staged changes", result.stderr)
                self.assertEqual(
                    (self.repo / ".git/index").read_bytes(), original_index
                )
                self.assertEqual(
                    self.git("rev-parse", "HEAD").stdout.strip(), self.initial
                )
                self.assertFalse((self.repo / ".git/index.lock").exists())
                self.assertNotEqual(
                    self.git(
                        "--no-replace-objects",
                        "diff",
                        "--cached",
                        "--quiet",
                        check=False,
                    ).returncode,
                    0,
                )

    def test_hidden_staged_gitlink_is_rejected_and_preserved(self):
        # A gitlink can reference any existing commit; no external submodule is
        # fetched or inspected. The second fixture commit is a distinct target.
        self.git(
            "update-index",
            "--add",
            "--cacheinfo",
            f"160000,{self.initial.decode()},hidden-submodule",
        )
        self.git("commit", "-m", "Add fixture gitlink")
        self.initial = self.git("rev-parse", "HEAD").stdout.strip()
        self.git(
            "update-index",
            "--cacheinfo",
            f"160000,{self.initial.decode()},hidden-submodule",
        )
        self.git("config", "diff.ignoreSubmodules", "all")
        self.assertEqual(
            self.git("diff", "--cached", "--quiet", check=False).returncode, 0
        )
        before = self.git(
            "diff", "--cached", "--ignore-submodules=none", "--binary"
        ).stdout
        (self.repo / "selected.txt").write_text("selected\n")
        for options in ((), ("--apply",)):
            result = self.backup(*options, "--", "selected.txt")
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(
                self.git(
                    "diff", "--cached", "--ignore-submodules=none", "--binary"
                ).stdout,
                before,
            )
            self.assertEqual(self.git("rev-parse", "HEAD").stdout.strip(), self.initial)

    def test_existing_index_lock_is_preserved(self):
        self.make_changes()
        lock = self.repo / ".git/index.lock"
        lock.write_text("owned by another Git process\n")
        result = self.backup("--apply", "--", "selected")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(lock.read_text(), "owned by another Git process\n")
        lock.unlink()
        self.assert_unchanged()

    def test_failed_commit_leaves_real_index_and_remote_unchanged(self):
        self.make_changes()
        remote = self.make_remote()
        hook = self.repo / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        result = self.backup("--apply", "--push", "backup", "main", "--", "selected")
        self.assertNotEqual(result.returncode, 0)
        self.assert_unchanged()
        self.assertEqual(
            self.git("rev-parse", "main", cwd=remote).stdout.strip(), self.initial
        )

    def make_remote(self):
        remote = self.root / "remote.git"
        self.git("init", "--bare", remote.as_posix())
        self.git("remote", "add", "backup", remote.as_posix())
        self.git("push", "backup", "main")
        return remote

    def test_push_requires_apply_and_explicit_valid_destination(self):
        self.make_changes()
        for args in (
            ("--push", "backup", "main"),
            ("--apply", "--push", "missing", "main"),
            ("--apply", "--push", "", "main"),
        ):
            self.assertNotEqual(self.backup(*args, "--", "selected").returncode, 0)
            self.assert_unchanged()
        self.make_remote()
        self.assertNotEqual(
            self.backup(
                "--apply", "--push", "backup", "../bad", "--", "selected"
            ).returncode,
            0,
        )
        self.assert_unchanged()

    def test_push_sends_selected_commit_only_to_explicit_branch(self):
        self.make_changes()
        remote = self.make_remote()
        self.git("tag", "unrequested-tag")
        self.git("config", "push.followTags", "true")
        self.git("config", "remote.backup.push", "refs/tags/*:refs/tags/*")
        result = self.backup(
            "--apply", "--push", "backup", "backup-copy", "--", "selected"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.git("rev-parse", "main", cwd=remote).stdout.strip(), self.initial
        )
        self.assertEqual(self.git("tag", "--list", cwd=remote).stdout, b"")
        self.assertEqual(
            self.git(
                "diff", "--name-only", self.initial, "backup-copy", cwd=remote
            ).stdout,
            b"selected/file with spaces.txt\n",
        )

    def test_no_change_does_not_push_existing_local_commits(self):
        remote = self.make_remote()
        (self.repo / "local.txt").write_text("local only\n")
        self.git("add", "local.txt")
        self.git("commit", "-m", "Must not be pushed by a no-op backup")
        result = self.backup("--apply", "--push", "backup", "main", "--", "tracked.txt")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.git("rev-parse", "main", cwd=remote).stdout.strip(), self.initial
        )

    def test_push_does_not_recurse_into_a_submodule_remote(self):
        outer_remote = self.make_remote()
        child = self.root / "child source"
        child.mkdir()
        self.git("init", "-b", "main", cwd=child)
        self.git("config", "user.name", "Backup Test", cwd=child)
        self.git("config", "user.email", "backup-test@example.invalid", cwd=child)
        (child / "tracked.txt").write_bytes(b"original nested content\n")
        self.git("add", "tracked.txt", cwd=child)
        self.git("commit", "-m", "Nested baseline", cwd=child)
        child_remote = self.root / "child remote.git"
        self.git("init", "--bare", "-b", "main", child_remote.as_posix())
        self.git("remote", "add", "origin", child_remote.as_posix(), cwd=child)
        self.git("push", "origin", "main", cwd=child)
        initial_child = self.git("rev-parse", "HEAD", cwd=child).stdout.strip()
        self.git(
            "-c",
            "protocol.file.allow=always",
            "submodule",
            "add",
            "--",
            child_remote.as_posix(),
            "nested",
        )
        self.git("commit", "-am", "Register nested fixture")
        self.git("push", "backup", "main")
        nested = self.repo / "nested"
        self.git("config", "user.name", "Backup Test", cwd=nested)
        self.git("config", "user.email", "backup-test@example.invalid", cwd=nested)
        self.git("remote", "add", "backup", child_remote.as_posix(), cwd=nested)
        (nested / "tracked.txt").write_bytes(b"nested commit must stay local\n")
        self.git("commit", "-am", "Unpublished nested content", cwd=nested)
        unpublished = self.git("rev-parse", "HEAD", cwd=nested).stdout.strip()
        self.git("config", "push.recurseSubmodules", "on-demand")
        result = self.backup("--apply", "--push", "backup", "main", "--", "nested")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.git("rev-parse", "main", cwd=outer_remote).stdout.strip(),
            self.git("rev-parse", "HEAD").stdout.strip(),
        )
        self.assertEqual(
            self.git("rev-parse", "main", cwd=child_remote).stdout.strip(),
            initial_child,
        )
        self.assertNotEqual(
            self.git(
                "cat-file", "-e", unpublished.decode(), cwd=child_remote, check=False
            ).returncode,
            0,
        )

    def test_scoped_deletion_and_leading_dash_filename(self):
        (self.repo / "tracked.txt").unlink()
        (self.repo / "--literal.txt").write_text("literal filename\n")
        result = self.backup("--apply", "--", "tracked.txt", "--literal.txt")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.git("diff", "--name-status", self.initial, "HEAD").stdout,
            b"A\t--literal.txt\nD\ttracked.txt\n",
        )

    def test_symlink_does_not_include_external_target(self):
        link = self.repo / "external-link"
        try:
            link.symlink_to(self.home / "private.txt")
        except OSError as exc:
            self.skipTest(f"symlinks unavailable: {exc}")
        result = self.backup("--apply", "--", "external-link")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(
            self.git("ls-tree", "HEAD", "external-link").stdout.startswith(b"120000 ")
        )
        self.assertNotIn(
            b"must stay outside backup", self.git("show", "HEAD:external-link").stdout
        )

    @unittest.skipIf(os.name == "nt", "Win32 disallows newline and colon filenames")
    def test_newline_and_pathspec_magic_filenames_are_literal(self):
        names = ["line\nbreak.txt", ":(top)*", "a:b"]
        for name in names:
            (self.repo / name).write_text("literal\n")
        (self.repo / "unselected.txt").write_text("not selected\n")
        result = self.backup("--apply", "--", *names)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            set(
                self.git(
                    "diff", "--name-only", "-z", self.initial, "HEAD"
                ).stdout.split(b"\0")[:-1]
            ),
            {name.encode() for name in names},
        )

    @unittest.skipIf(os.name == "nt", "Unix permits literal backslash filenames")
    def test_unix_backslash_filename_remains_literal(self):
        name = "literal\\name.txt"
        (self.repo / name).write_text("literal\n")
        result = self.backup("--apply", "--", name)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.git("diff", "--name-only", "-z", self.initial, "HEAD").stdout,
            name.encode() + b"\0",
        )


if __name__ == "__main__":
    unittest.main()
