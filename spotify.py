import json

import requests

OAUTH = 'BQCj4LbjyxNOt3kJTENe0BS1GmHbFTewisgpEAaAbrmQiyTClPb1UnWuEqiBJx65Cf8vyF8UPL8xC2WrcDyRZDalRJLt-0Du7yxSU2As47kTPWP29KPfDUYXqzfUaq8iUOU1JH1SZ2FvSLu2ecCQHm9kHbPeBaDYv1aRRKwFqd37jrPgm4fXAGUEb6IZQR75Me6BD3U69USrOwAKQWMc3ljtTnRxiIA-fQWYl5w-GZ2fpRJvQQ79w9MJC0uXpRnPxNl-Nocbn86PHwMP'
HEADERS = headers = {"Authorization": "Bearer " + OAUTH, "Accept": "application/json"}


def doRequest(url, params={}):
    return json.loads(
        requests.get(url, headers=HEADERS,
                     params=params).text)


def getTopTracks():
    r = doRequest('https://api.spotify.com/v1/me/top/tracks',
                  {'limit': 50, 'time_range': 'long_term'})
    for track in sorted(r['items'], key=lambda x: -x['popularity']):
        yield track


def getTopArtists():
    r = doRequest('https://api.spotify.com/v1/me/top/artists',
                  {'limit': 50, 'time_range': 'long_term'})
    for artist in sorted(r['items'], key=lambda x: -x['popularity']):
        yield artist


def getPlaylists():
    r = json.loads(requests.get('https://api.spotify.com/v1/me/playlists', headers=HEADERS,
                                params={'limit': 1, 'time_range': 'long_term'}).text)
    for playlist in r['items']:
        playlist['tracks'] = doRequest(playlist['tracks']['href'])
        yield playlist


def getPlaylistTracks(id):
    request = doRequest('https://api.spotify.com/v1/users//playlists/%s/tracks' % id)
    for track in request['items']:
        yield track


def getPlaylistTrackIds(id):
    for track in getPlaylistTracks(playlist['id']):
        yield track['track']['id']


def getAudioFeaturesForPlaylist(id):
    joint_ids = ','.join(getPlaylistTrackIds(id))
    audio_features = doRequest('https://api.spotify.com/v1/audio-features', params={'ids': joint_ids})[
        'audio_features']
    yield from audio_features


if __name__ == "__main__":
    for playlist in getPlaylists():
        print(list(getAudioFeaturesForPlaylist(playlist['id'])))
