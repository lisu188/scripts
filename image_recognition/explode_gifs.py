import os
import shutil
from multiprocessing.pool import Pool

from label import explode_gif, explode_mp4, explode_webm, get_file_list
from paths import LABELED_DIR


def explode_gif_file(path):
    directory = os.path.dirname(path)
    for frame in explode_gif(path):
        shutil.copy(frame, directory)


def explode_webm_file(path):
    directory = os.path.dirname(path)
    for frame in explode_webm(path):
        shutil.copy(frame, directory)


def explode_mp4_file(path):
    directory = os.path.dirname(path)
    for frame in explode_mp4(path):
        shutil.copy(frame, directory)


if __name__ == "__main__":
    with Pool(16) as pool:
        pool.map(explode_gif_file, get_file_list(str(LABELED_DIR), "gif"))
    with Pool(16) as pool:
        pool.map(explode_webm_file, get_file_list(str(LABELED_DIR), "webm"))
    with Pool(16) as pool:
        pool.map(explode_mp4_file, get_file_list(str(LABELED_DIR), "mp4"))
