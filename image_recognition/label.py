#!/usr/bin/env bash
import hashlib
import os
import shutil
import subprocess
from collections import Counter
from multiprocessing.pool import Pool
from random import shuffle

import sys

THRESHOLD_HIGH = 0.8
THRESHOLD_MEDIUM = 0.4
FRAMES = 10


def rm_rf(path):
    print("Removing: %s" % path)
    subprocess.check_output(['rm', '-rf', path])


def get_file_list(dir, *ext):
    for root, dirs, files in os.walk(dir):
        for ex in ext:
            for file in files:
                if file.endswith("." + ex):
                    yield os.path.join(root, file)


def get_file_list_shuffled(dir, *ext):
    data = list(get_file_list(dir, *ext))
    shuffle(data)
    yield from data


def get_top(result):
    current_label = ''
    current_confidence = 0
    for label, confidenc in result.items():
        if confidenc > current_confidence:
            current_label = label
            current_confidence = confidenc
    return current_label, current_confidence


def recognize_image(image):
    try:
        output = subprocess.check_output(
            ['python3', 'label_image.py', '--graph=/home/andrz/graph.pb', '--labels=/home/andrz/output_labels.txt',
             '--input_layer=Placeholder', '--output_layer=final_result', "--input_height=331", "--input_width=331",
             '--image=%s' % image])
        ret = {}
        for line in str(output, 'UTF-8').splitlines():
            splitted = line.split()
            ret[splitted[0]] = float(splitted[1])
        return ret
    except:
        return {"ERROR": 1.0}


def explode_gif(gif_path):
    name = get_raw_file_name(gif_path)
    tmp_dir = os.path.join('/home/andrz/explode', name)
    dest_path = os.path.join('/home/andrz/explode', name, name + 'EXPLODED.jpg')
    dest_dir = os.path.dirname(dest_path)
    if not os.path.exists(tmp_dir):
        os.makedirs(tmp_dir)
        print("Exploding: %s to: %s" % (gif_path, dest_path))
        subprocess.check_output(['convert', '-coalesce', gif_path, dest_path])
    frames = list(get_file_list(dest_dir, 'jpg'))
    frames.sort(key=lambda file: int(get_raw_file_name(file).split("-")[-1]) if len(frames) > 0 else 0)
    return list(skip_frames(frames))


def explode_webm(webm_path):
    name = get_raw_file_name(webm_path)
    tmp_dir = os.path.join('/home/andrz/explode', name)
    dest_path = os.path.join('/home/andrz/explode', name, name + 'EXPLODED-%04d.jpg')
    dest_dir = os.path.dirname(dest_path)
    if not os.path.exists(tmp_dir):
        os.makedirs(tmp_dir)
        print("Exploding: %s to: %s" % (webm_path, dest_path))
        subprocess.check_output(['ffmpeg', '-i', webm_path, dest_path, '-hide_banner'])
    frames = list(get_file_list(dest_dir, 'jpg'))
    frames.sort(key=lambda file: int(get_raw_file_name(file).split("-")[-1]))
    return list(skip_frames(frames))


def explode_mp4(mp4_path):
    name = get_raw_file_name(mp4_path)
    tmp_dir = os.path.join('/home/andrz/explode', name)
    dest_path = os.path.join('/home/andrz/explode', name, name + 'EXPLODED-%04d.jpg')
    dest_dir = os.path.dirname(dest_path)
    if not os.path.exists(tmp_dir):
        os.makedirs(tmp_dir)
        print("Exploding: %s to: %s" % (mp4_path, dest_path))
        subprocess.check_output(['ffmpeg', '-i', mp4_path, dest_path, '-hide_banner'])
    frames = list(get_file_list(dest_dir, 'jpg'))
    frames.sort(key=lambda file: int(get_raw_file_name(file).split("-")[-1]))
    return list(skip_frames(frames))


def skip_frames(frames):
    skip_factor = len(frames) // FRAMES
    for i in range(len(frames)):
        if skip_factor == 0 or i % skip_factor == 0:
            yield frames[i]


def recognize_gif(path):
    file_list = list(explode_gif(path))
    total = sum(map(Counter, map(recognize_image, file_list)), Counter())
    avg_total = {}
    for key, value in total.items():
        avg_total[key] = value / len(file_list)
    return avg_total


def recognize_webm(path):
    file_list = explode_webm(path)
    total = sum(map(Counter, map(recognize_image, file_list)), Counter())
    avg_total = {}
    for key, value in total.items():
        avg_total[key] = value / len(file_list)
    return avg_total


def recognize_mp4(path):
    file_list = explode_mp4(path)
    total = sum(map(Counter, map(recognize_image, file_list)), Counter())
    avg_total = {}
    for key, value in total.items():
        avg_total[key] = value / len(file_list)
    return avg_total


def get_raw_file_name(path):
    return os.path.splitext(os.path.basename(path))[0]


def get_raw_dir_name(path):
    return os.path.basename(os.path.dirname(path))


def get_file_extension(path):
    return os.path.splitext(os.path.basename(path))[1][1:]


def md5(fname):
    hash_md5 = hashlib.md5()
    with open(fname, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()


def run_recognition(path):
    recognizer = RECOGNITION_HANDLER[get_file_extension(path)]
    top = get_top(recognizer(path))
    print(path, top[0], top[1])
    tmp_dir = os.path.join('/home/andrz/data/test', top[0])
    if not os.path.exists((tmp_dir)):
        os.makedirs(tmp_dir)
    raw_file = get_raw_file_name(path)
    raw_extension = get_file_extension(path)
    shutil.move(path,
                os.path.join('/home/andrz/data/test', top[0], top[0].upper() + "-"
                                                                               "{0:.5f}".format(top[1]) + "-" + str(
                    md5(path).upper()) + "." + raw_extension))


RECOGNITION_HANDLER = {
    "jpg": recognize_image,
    "png": recognize_image,
    "gif": recognize_gif,
    "webm": recognize_webm,
    "mp4": recognize_mp4
}

if __name__ == '__main__':
    if len(sys.argv) > 1:
        print(RECOGNITION_HANDLER[get_file_extension(sys.argv[1])](sys.argv[1]))
    else:
        with Pool(16) as pool:
            pool.map(run_recognition,
                     get_file_list_shuffled("/home/andrz/data/images", 'webm', 'gif', 'jpg', 'png', 'mp4'))
