import json
from io import BytesIO
from zipfile import ZipFile

import requests

if __name__ == '__main__':
    for id in json.loads(requests.get("http://middleware.hopto.org:5000/api/signatures/list").text):
        data = BytesIO()
        data.write(requests.get("http://middleware.hopto.org:5000/api/signatures" + "?id=" + id).content)
        zip_file = ZipFile(data)
        for file in zip_file.filelist:
            open("data/" + id + ".json", "wb").write(zip_file.open(file).read())
