import os

from label import get_file_list
from paths import LABELED_DIR


if __name__ == "__main__":
    files = {}
    for file in get_file_list(str(LABELED_DIR), "gif"):
        dirname = os.path.basename(os.path.dirname(file))
        files.setdefault(dirname, []).append(os.path.basename(file))

    reverse_files = {}
    for file in get_file_list(str(LABELED_DIR), "gif"):
        base_name = os.path.basename(file)
        reverse_files.setdefault(base_name, [])
        for key, names in files.items():
            if base_name in names and key not in reverse_files[base_name]:
                reverse_files[base_name].append(key)

    for key, value in reverse_files.items():
        if len(value) > 1:
            print(key, value)
