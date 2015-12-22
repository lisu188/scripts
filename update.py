#!/usr/local/bin/python3
import os
from subprocess import Popen, PIPE


class SourceControlUpdater:
    def update(self):
        for dir in os.listdir(self.dir):
            os.chdir(self.dir)
            if os.path.isdir(dir):
                print('\nIn directory: ' + dir)
                os.chdir(dir)
                Popen(self.command, stdin=PIPE).communicate()


class GitUpdater(SourceControlUpdater):
    def __init__(self):
        self.dir = '/home/andrzejlis/git'
        self.command = ['/usr/bin/git', 'pull']


class SvnUpdater(SourceControlUpdater):
    def __init__(self):
        self.dir = '/home/andrzejlis/svn'
        self.command = ['/usr/bin/svn', 'update']


class HgUpdater(SourceControlUpdater):
    def __init__(self):
        self.dir = '/home/andrzejlis/hg'
        self.command = ['/usr/bin/hg', 'update']


if __name__ == '__main__':
    GitUpdater().update()
    SvnUpdater().update()
    # HgUpdater().update()
