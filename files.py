#!/bin/env python
import os
import sys
from queue  import PriorityQueue
from math import floor
def get_size(path):
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(path):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            total_size += os.path.getsize(fp)
    return total_size



def to_eng(number):
    if(floor(number/1000000000)):
        return str(floor(number/1000000000))+"GB"
    if(floor(number/1000000)):
        return str(floor(number/1000000))+"MB"
    if(floor(number/1000)):
        return str(floor(number/1000))+"KB"
    return str(number)+"B"


def main():
    PATH = sys.argv[1]
    SIZE = int(sys.argv[2])

    files = PriorityQueue()

    for dirpath, dirnames, filenames in os.walk(PATH):
        for d in dirnames:
            path = os.path.join(dirpath, d)
            try:
                if files.qsize() > SIZE:
                    files.get()
                files.put((get_size(path), path))
            except Exception:
                pass

    def qiter(q):
        while not q.empty():
            yield q.get()

    for path in reversed(list(qiter(files))):
        print(path[1] + " " + to_eng(path[0]))


if __name__ == '__main__':
    main()
