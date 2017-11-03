import os


def getFileList(dir, *ext):
    for root, dirs, files in os.walk(dir):
        for ex in ext:
            for file in files:
                if file.endswith("." + ex):
                    yield os.path.join(root, file)
