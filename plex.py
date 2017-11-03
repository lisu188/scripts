import json

import requests

PLEX_URL = 'http://192.168.1.100:32400'

HEADERS = headers = {"X-Plex-Token": "3jVJc549jxQe1NW6mCzW", "Accept": "application/json"}


class Movie:
    def __init__(self, data):
        self.title = get_title(data)
        self.paths = get_file_name(data)


def get_serials():
    return json.loads(requests.get(PLEX_URL + '/library/sections/5/all',
                                   headers=HEADERS).text)


def get_url(postfix):
    return json.loads(requests.get(PLEX_URL + postfix,
                                   headers=HEADERS).text)


def get_movies():
    return json.loads(requests.get('http://192.168.1.100:32400/library/sections/1/all',
                                   headers=HEADERS).text)


def get_title(data):
    return data['title']


def get_file_name(data):
    return list(map(lambda x: x['file'], get_url(data['key'])['MediaContainer']['Metadata'][0]['Media'][0]['Part']))


def get_file_paths(data):
    file_paths = {}
    for movie in data['MediaContainer']['Metadata']:
        file_paths[get_title(movie)] = get_file_name(movie)
    return file_paths


if __name__ == "__main__":
    # print(get_file_paths(get_serials()))
    print(get_file_paths(get_movies()))
