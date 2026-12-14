from label import get_file_list, get_raw_file_name
from paths import DATA_DIR


if __name__ == "__main__":
    file_names = {}
    for file in get_file_list(str(DATA_DIR), "jpg", "png", "gif", "webm"):
        raw_name = get_raw_file_name(file)
        file_names.setdefault(raw_name, file)
    print(len(file_names))
