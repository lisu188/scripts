#!/usr/local/bin/python3

import os
from abc import ABCMeta, abstractmethod
from multiprocessing import Pool
from shutil import move
from subprocess import Popen, PIPE
from sys import argv

from mutagen.easyid3 import EasyID3

BLACKLIST = ['/', '*', '?']
MP3 = ".mp3"

MP3GAIN = ["/usr/local/bin/mp3gain"]
ARGS = ["-r", "-c", "-d", "11"]
TAGS = ['artist', 'album', 'title']


def removeEmptyFolders(path):
    if not os.path.isdir(path):
        return

    # remove empty subfolders
    files = os.listdir(path)
    if len(files):
        for f in files:
            fullpath = os.path.join(path, f)
            if os.path.isdir(fullpath):
                removeEmptyFolders(fullpath)

    # if folder empty, delete it
    files = os.listdir(path)
    if len(files) == 0:
        print("Removing empty folder:" + path)
        os.rmdir(path)


def getFileList(dir, ext):
    for root, dirs, files in os.walk(dir):
        for file in files:
            if file.endswith("." + ext):
                yield os.path.join(root, file)


class Normalizer(metaclass=ABCMeta):
    def __call__(self, file):
        if file:
            try:
                self.normalize(file)
                print('\t' + self.__class__.__name__ + ": Processed " + file)
                return file
            except Exception as err:
                print('\t' + self.__class__.__name__ + ": Failed " + file)

    @abstractmethod
    def normalize(self, file):
        pass


class SoundNormalizer(Normalizer):
    def normalize(self, file):
        Popen(MP3GAIN + ARGS + [file], stdout=PIPE, stderr=PIPE).communicate()
        return file


class TagCleanNormalizer(Normalizer):
    def normalize(self, file):
        audio = EasyID3(file)

        tag = EasyID3()
        tag['artist'] = audio['artist'][0]
        tag['album'] = audio['album'][0]
        tag['title'] = audio['title'][0]

        tag.save(file)
        return file


class TagNormalizer(Normalizer):
    def normalize(self, file):
        oldaudio = EasyID3(file)
        audio = EasyID3(file)
        tags_dict = {}
        for tag in TAGS:
            audio[tag] = audio[tag][0].title()
        if oldaudio != audio:
            audio.save()
        return file


class PathNormalizer(Normalizer):
    def __init__(self, out):
        self.out = out

    def normalize_name(self, string):
        for token in BLACKLIST:
            string = string.replace(token, '_')
        return string

    def normalize(self, file):
        audio = EasyID3(file)
        artist = [self.normalize_name(audio["artist"][0])]
        album = [self.normalize_name(audio["album"][0])]
        title = [self.normalize_name(audio["title"][0])]
        title[0] += MP3
        dirName = os.path.join(*([self.out] + artist + album))
        if not os.path.exists(dirName):
            os.makedirs(dirName)
        newPath = os.path.join(*([self.out] + artist + album + title))
        move(file, newPath)
        return file


def normalize(normalizers, data):
    with Pool() as pool:
        iter = data
        for normalizer in normalizers:
            iter = pool.imap_unordered(normalizer, iter)
        for file in iter:
            if file:
                print("Processed: " + file)


if __name__ == "__main__":
    from signal import signal, SIGINT

    signal(SIGINT, lambda s, f: None)
    IN = argv[1]
    OUT = argv[2]
    normalize([SoundNormalizer(), TagNormalizer(), PathNormalizer(OUT)], getFileList(IN, "mp3"))
    removeEmptyFolders(IN)
    removeEmptyFolders(OUT)
