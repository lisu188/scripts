from urllib.request import urlopen
from pathlib import Path


BASE_URL = "https://www.beautifulfractals.com/wp-content/uploads/"


def download(url, name):
    target = Path(name)
    if target.exists():
        return
    with urlopen(url, timeout=30) as response:
        target.write_bytes(response.read())


for index in range(1, 75):
    filename = f"FRAKTAL{index:05d}.jpg"
    url = f"{BASE_URL}{index:05d}-1920x1200.jpg"
    download(url, filename)
