#!/usr/bin/env python3

import hashlib
import os
import shutil
import subprocess
from collections import Counter
from multiprocessing.pool import Pool
from random import shuffle

import sys

from paths import EXPLODE_DIR, GRAPH_PATH, IMAGES_DIR, LABELS_PATH, TEST_DIR


THRESHOLD_HIGH = 0.8
THRESHOLD_MEDIUM = 0.4
FRAMES = 10


def rm_rf(path):
    target = os.path.abspath(path)
    print("Removing: %s" % target)
    if os.path.isdir(target) and not os.path.islink(target):
        shutil.rmtree(target)
    elif os.path.exists(target) or os.path.islink(target):
        os.unlink(target)


def get_file_list(directory, *extensions):
    for root, dirs, files in os.walk(directory):
        for extension in extensions:
            for file in files:
                if file.endswith("." + extension):
                    yield os.path.join(root, file)


def get_file_list_shuffled(directory, *extensions):
    data = list(get_file_list(directory, *extensions))
    shuffle(data)
    yield from data


def get_top(result):
    current_label = ""
    current_confidence = 0
    for label, confidence in result.items():
        if confidence > current_confidence:
            current_label = label
            current_confidence = confidence
    return current_label, current_confidence


def recognize_image(image):
    try:
        output = subprocess.check_output(
            [
                "python3",
                "label_image.py",
                f"--graph={GRAPH_PATH}",
                f"--labels={LABELS_PATH}",
                "--input_layer=Placeholder",
                "--output_layer=final_result",
                "--input_height=331",
                "--input_width=331",
                f"--image={image}",
            ],
            text=True,
        )
        result = {}
        for line in output.splitlines():
            parts = line.split()
            result[parts[0]] = float(parts[1])
        return result
    except (OSError, subprocess.CalledProcessError, ValueError, IndexError):
        return {"ERROR": 1.0}


def explode_gif(gif_path):
    name = get_raw_file_name(gif_path)
    temp_dir = EXPLODE_DIR / name
    destination = temp_dir / f"{name}EXPLODED.jpg"
    temp_dir.mkdir(parents=True, exist_ok=True)
    if not any(temp_dir.iterdir()):
        print("Exploding: %s to: %s" % (gif_path, destination))
        subprocess.check_call(["convert", "-coalesce", gif_path, str(destination)])
    frames = list(get_file_list(str(temp_dir), "jpg"))
    frames.sort(key=lambda file: int(get_raw_file_name(file).split("-")[-1]))
    return list(skip_frames(frames))


def explode_webm(webm_path):
    name = get_raw_file_name(webm_path)
    temp_dir = EXPLODE_DIR / name
    destination = temp_dir / f"{name}EXPLODED-%04d.jpg"
    temp_dir.mkdir(parents=True, exist_ok=True)
    if not any(temp_dir.iterdir()):
        print("Exploding: %s to: %s" % (webm_path, destination))
        subprocess.check_call(["ffmpeg", "-i", webm_path, str(destination), "-hide_banner"])
    frames = list(get_file_list(str(temp_dir), "jpg"))
    frames.sort(key=lambda file: int(get_raw_file_name(file).split("-")[-1]))
    return list(skip_frames(frames))


def explode_mp4(mp4_path):
    name = get_raw_file_name(mp4_path)
    temp_dir = EXPLODE_DIR / name
    destination = temp_dir / f"{name}EXPLODED-%04d.jpg"
    temp_dir.mkdir(parents=True, exist_ok=True)
    if not any(temp_dir.iterdir()):
        print("Exploding: %s to: %s" % (mp4_path, destination))
        subprocess.check_call(["ffmpeg", "-i", mp4_path, str(destination), "-hide_banner"])
    frames = list(get_file_list(str(temp_dir), "jpg"))
    frames.sort(key=lambda file: int(get_raw_file_name(file).split("-")[-1]))
    return list(skip_frames(frames))


def skip_frames(frames):
    if not frames:
        return
    skip_factor = max(1, len(frames) // FRAMES)
    for index, frame in enumerate(frames):
        if index % skip_factor == 0:
            yield frame


def recognize_media(path, recognizer):
    files = list(recognizer(path))
    if not files:
        return {"ERROR": 1.0}
    total = sum(map(Counter, map(recognize_image, files)), Counter())
    return {key: value / len(files) for key, value in total.items()}


def recognize_gif(path):
    return recognize_media(path, explode_gif)


def recognize_webm(path):
    return recognize_media(path, explode_webm)


def recognize_mp4(path):
    return recognize_media(path, explode_mp4)


def get_raw_file_name(path):
    return os.path.splitext(os.path.basename(path))[0]


def get_raw_dir_name(path):
    return os.path.basename(os.path.dirname(path))


def get_file_extension(path):
    return os.path.splitext(os.path.basename(path))[1][1:]


def md5(fname):
    hash_md5 = hashlib.md5()
    with open(fname, "rb") as source:
        for chunk in iter(lambda: source.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()


def run_recognition(path):
    extension = get_file_extension(path)
    recognizer = RECOGNITION_HANDLER[extension]
    top = get_top(recognizer(path))
    print(path, top[0], top[1])
    target_dir = TEST_DIR / top[0]
    target_dir.mkdir(parents=True, exist_ok=True)
    raw_extension = get_file_extension(path)
    target = target_dir / (
        top[0].upper()
        + "-"
        + "{0:.5f}".format(top[1])
        + "-"
        + md5(path).upper()
        + "."
        + raw_extension
    )
    shutil.move(path, target)


RECOGNITION_HANDLER = {
    "jpg": recognize_image,
    "png": recognize_image,
    "gif": recognize_gif,
    "webm": recognize_webm,
    "mp4": recognize_mp4,
}


if __name__ == "__main__":
    if len(sys.argv) > 1:
        extension = get_file_extension(sys.argv[1])
        print(RECOGNITION_HANDLER[extension](sys.argv[1]))
    else:
        with Pool(16) as pool:
            pool.map(
                run_recognition,
                get_file_list_shuffled(str(IMAGES_DIR), "webm", "gif", "jpg", "png", "mp4"),
            )
