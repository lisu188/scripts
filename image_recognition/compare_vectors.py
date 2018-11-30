import os
import shutil

import sys
from label import get_file_list
from \
    label import get_raw_dir_name
from label import get_raw_file_name


def load_vector(path):
    return map(float, open(path).read().split(','))


def diff(vec1, vec2):
    def erms(vals):
        return (vals[0] - vals[1]) * (vals[0] - vals[1])

    return sum(map(erms, zip(vec1, vec2)))


if __name__ == '__main__':
    file1 = sys.argv[1]
    vec1 = list(load_vector(file1))
    vectors = map(lambda path: (path, load_vector(path)), get_file_list('/home/andrz/bottleneck', 'txt'))
    similiarity = []
    for path, vector in vectors:
        similiarity.append((path, diff(vec1, vector)))
    similiarity.sort(key=lambda x: x[1])
    for x, y in similiarity[0:100]:
        file_name = '.'.join((get_raw_file_name(x)).split('.')[0:2]).split('_https')[0]
        dir_name = get_raw_dir_name(x)
        try:
            shutil.copy(os.path.join('/home/andrz/data/labeled', dir_name, file_name),
                        os.path.join('/home/andrz/data/similar', file_name))
        except:
            pass
