import os
import shutil
from multiprocessing.pool import Pool

from label import explode_mp4
from label import explode_webm
from label import get_file_list, explode_gif


def explode_gif_file(f):
    dirname = os.path.dirname(f)
    for f in explode_gif(f):
        shutil.copy(f, dirname)


def explode_webm_file(f):
    dirname = os.path.dirname(f)
    for f in explode_webm(f):
        shutil.copy(f, dirname)


def explode_mp4_file(f):
    dirname = os.path.dirname(f)
    for f in explode_mp4(f):
        shutil.copy(f, dirname)


if __name__ == '__main__':
    with Pool(16) as pool:
        pool.map(explode_gif_file, get_file_list("/home/andrz/data/labeled", 'gif'))
    with Pool(16) as pool:
        pool.map(explode_webm_file, get_file_list("/home/andrz/data/labeled", 'webm'))
    with Pool(16) as pool:
        pool.map(explode_mp4_file, get_file_list("/home/andrz/data/labeled", 'mp4'))
