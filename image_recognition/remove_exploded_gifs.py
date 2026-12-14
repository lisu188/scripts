from multiprocessing.pool import Pool

from label import get_file_list, rm_rf
from paths import LABELED_DIR


if __name__ == "__main__":
    with Pool(16) as pool:
        pool.map(
            rm_rf,
            filter(
                lambda file: "EXPLODED" in file,
                get_file_list(str(LABELED_DIR), "jpg"),
            ),
        )
