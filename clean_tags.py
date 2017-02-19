#!/usr/local/bin/python3

import sys

from mp3sort import normalize, TagCleanNormalizer
from zutil import getFileList

if __name__ == "__main__":
    from signal import signal, SIGINT

    signal(SIGINT, lambda s, f: None)
    normalize([TagCleanNormalizer()], getFileList(sys.argv[1], "mp3"))
