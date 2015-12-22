#!/usr/local/bin/python3
import sys

from mutagen.easyid3 import EasyID3

from mp3sort import getFileList

if __name__ == "__main__":
    for file in getFileList(sys.argv[1], 'mp3'):
        try:
            EasyID3(file)
        except:
            print(file)
