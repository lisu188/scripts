#!/usr/local/bin/python3

import argparse
import os
from fnmatch import fnmatch
from functools import partial
from multiprocessing import Pool
from subprocess import Popen, PIPE
from time import time\nfrom pathlib import Path

import xmms
from mutagen.easyid3 import EasyID3


def file_gen(dir, ext):
    for root, dirs, files in os.walk(dir):
        for file in files:
            if file.endswith("." + ext):
                yield os.path.join(root, file)


def match(first, second):
    for f in first:
        for s in second:
            if fnmatch(f.lower(), s.lower()) or fnmatch(s.lower(), f.lower()):
                return True


def can_play(file, args):
    try:
        metadata = EasyID3(file)
        if match(args.artist, metadata['artist']) and match(args.album, metadata['album']) and match(args.title,
                                                                                                     metadata['title']):
            return file
    except:
        pass


def get_playlist_files():
    for i in range(xmms.get_playlist_length()):
        yield i, xmms.get_playlist_file(i)


def next(args):
    prev = xmms.get_playlist_pos()
    xmms.playlist_next()
    while xmms.get_playlist_pos() == prev:
        pass
    print(xmms.get_playlist_title(xmms.get_playlist_pos()))


def prev(args):
    prev = xmms.get_playlist_pos()
    xmms.playlist_prev()
    while xmms.get_playlist_pos() == prev:
        pass
    print(xmms.get_playlist_title(xmms.get_playlist_pos()))


def jump(args):
    for i, file in get_playlist_files():
        if can_play(file, parse_arguments(['-title', ' '.join(args)])):
            xmms.set_playlist_pos(i)
            return


def filter_files(selector, generator):
    with Pool(5) as pool:
        for file in pool.imap_unordered(selector, generator):
            if file:
                yield (file)


def parse_arguments(args=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('-e', action='store_true')
    parser.add_argument('-m', nargs='+')
    parser.add_argument('-artist', nargs='+', default=['*'])
    parser.add_argument('-album', nargs='+', default=['*'])
    parser.add_argument('-title', nargs='+', default=['*'])
    parser.add_argument('args', nargs=argparse.REMAINDER)
    return parser.parse_args(args)


def main():
    start = time()

    args = parse_arguments()

    if args.m:
        globals()[args.m[0]](args.m[1:])
        return

    if not xmms.is_running():
        Popen(['xmms'], stdout=PIPE, stdin=PIPE, stderr=PIPE)

    while not xmms.is_running():
        pass

    if not args.e:
        xmms.playlist_clear()

    def cb(file):
        xmms.playlist_add_url_string(file)
        if not xmms.is_playing():
            xmms.play()

    func = partial(can_play, args=args)
    music_dir = Path(os.environ.get("MUSIC_DIR", str(Path.home() / "Music"))).expanduser()\n    if not music_dir.is_dir():\n        raise SystemExit(f"Music directory not found: {music_dir}. Set MUSIC_DIR.")\n    gen = file_gen(str(music_dir), "mp3")
    for file in filter_files(func, gen):
        cb(file)
    end = time()
    print("Time: %f seconds..." % (end - start))


if __name__ == "__main__":
    main()
