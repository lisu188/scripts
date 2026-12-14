import os
import sys

from zutil import getFileList

to_replace = {
    "ą": "a",
    "ć": "c",
    "ę": "e",
    "ł": "l",
    "ń": "n",
    "ó": "o",
    "ś": "s",
    "ź": "z",
    "ż": "z"
}


def replace(str):
    for fro, to in to_replace.items():
        str = str.replace(fro, to).replace(fro.upper(), to.upper())
    return str


if __name__ == '__main__':
    if len(sys.argv) > 1:
        paths = sys.argv[1:]
    else:
        paths = [input("Type path...\n")]
    for path in paths:
        for file in getFileList(path, "txt"):
            open(file.replace(".txt", ".srt"), "w", encoding="utf-8").write(open(file, encoding="utf-8").read())
            os.remove(file)
        for file in getFileList(path, "srt", "txt"):
            try:
                old_text = open(file, encoding="utf-8").read()
                new_text = replace(old_text)
                if old_text != new_text:
                    open(file, "w", encoding="utf-8").write(new_text)
                    print("Processed: " + file)
            except:
                print("Cannot process: " + file)
    input("Press any key...")
