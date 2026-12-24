import os
import shutil
import sys

from label import get_file_list, get_raw_dir_name, get_raw_file_name
from paths import BOTTLENECK_DIR, LABELED_DIR, SIMILAR_DIR


def load_vector(path):
    with open(path, encoding="utf-8") as source:
        return map(float, source.read().split(","))


def diff(vec1, vec2):
    def erms(values):
        return (values[0] - values[1]) ** 2

    return sum(map(erms, zip(vec1, vec2)))


if __name__ == "__main__":
    file1 = sys.argv[1]
    vec1 = list(load_vector(file1))
    vectors = (
        (path, load_vector(path))
        for path in get_file_list(str(BOTTLENECK_DIR), "txt")
    )
    similarity = []
    for path, vector in vectors:
        similarity.append((path, diff(vec1, vector)))
    similarity.sort(key=lambda item: item[1])
    SIMILAR_DIR.mkdir(parents=True, exist_ok=True)
    for path, _ in similarity[:100]:
        file_name = ".".join(get_raw_file_name(path).split(".")[0:2]).split("_https")[0]
        dir_name = get_raw_dir_name(path)
        source = LABELED_DIR / dir_name / file_name
        try:
            shutil.copy(source, SIMILAR_DIR / file_name)
        except OSError:
            pass
