from multiprocessing.pool import Pool

from label import get_file_list, rm_rf

if __name__ == '__main__':
    with Pool(16) as pool:
        pool.map(rm_rf, filter(lambda file: "EXPLODED" in file, get_file_list("/home/andrz/data/labeled", 'jpg')))
