#!/usr/bin/env python3

import os
import subprocess
from pathlib import Path


class SourceControlUpdater:
    def __init__(self, directory, command):
        self.directory = Path(directory).expanduser()
        self.command = command

    def update(self):
        if not self.directory.is_dir():
            print(f"Skipping missing directory: {self.directory}")
            return

        for repository in sorted(self.directory.iterdir()):
            if not repository.is_dir():
                continue
            print(f"\nIn directory: {repository}")
            result = subprocess.run(self.command, cwd=repository, check=False)
            if result.returncode:
                print(f"Update failed ({result.returncode}): {repository}")


class GitUpdater(SourceControlUpdater):
    def __init__(self):
        super().__init__(
            os.environ.get("GIT_REPOS_DIR", str(Path.home() / "git")),
            [os.environ.get("GIT_EXECUTABLE", "git"), "pull"],
        )


class SvnUpdater(SourceControlUpdater):
    def __init__(self):
        super().__init__(
            os.environ.get("SVN_REPOS_DIR", str(Path.home() / "svn")),
            [os.environ.get("SVN_EXECUTABLE", "svn"), "update"],
        )


class HgUpdater(SourceControlUpdater):
    def __init__(self):
        super().__init__(
            os.environ.get("HG_REPOS_DIR", str(Path.home() / "hg")),
            [os.environ.get("HG_EXECUTABLE", "hg"), "update"],
        )


if __name__ == "__main__":
    GitUpdater().update()
    SvnUpdater().update()
