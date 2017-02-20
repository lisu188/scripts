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
        path = sys.argv[1]
    else:
        path = input("Type path...\n")
    for file in getFileList(path, "srt"):
        print("Processing: " + file)
        try:
            text = replace(open(file).read())
            open(file, "w").write(text)
            print("Processed: " + file)
        except:
            print("Cannot process: " + file)

    input("Press any key...")
