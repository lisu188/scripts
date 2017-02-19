import os


def getFileList(dir, ext):
    for root, dirs, files in os.walk(dir):
        for file in files:
            if file.endswith("." + ext):
                yield os.path.join(root, file)
