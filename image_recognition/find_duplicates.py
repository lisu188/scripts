import os

from label import get_file_list

if __name__ == '__main__':
    files = {}
    for file in get_file_list("/home/andrz/data/labeled", 'gif'):
        dirname = os.path.basename(os.path.dirname(file))
        if not dirname in files:
            files[dirname] = []
        files[dirname].append(os.path.basename(file))
    rev_files = {}
    for file in get_file_list("/home/andrz/data/labeled", 'gif'):
        base_name = os.path.basename(file)
        if not base_name in rev_files:
            rev_files[base_name] = []
        for key in files:
            if base_name in files[key] and not key in rev_files[base_name]:
                rev_files[base_name].append(key)
    for key, value in rev_files.items():
        if len(value) > 1:
            print(key, value)
