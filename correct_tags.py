#!/usr/local/bin/python3
import fileinput
import os

from mutagen.easyid3 import EasyID3

for line in fileinput.input():
    file = line.strip()
    dir, title = os.path.split(file)
    dir, album = os.path.split(dir)
    dir, artist = os.path.split(dir)

    if (title.lower().endswith(".mp3")):
        title = title[:-4]

    tag = EasyID3()
    tag['artist'] = artist
    tag['album'] = album
    tag['title'] = title

    tag.save(file)

    print(tag)
