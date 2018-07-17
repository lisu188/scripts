import json

import requests

CLIENT_ID = '1aa49071301549ad869e22dfb5e4982c'

SHORT_TERM = 'short_term'

MID_TERM = 'medium_term'

LONG_TERM = 'long_term'

# TODO: batch this
NO_TRACKS = 50
NO_ARTISTS = 50

OAUTH = 'BQAm0RXrVrqycs4EHHgPXErWLwuylXlb9xFp2H6izVQfgWTXayIEg4UkRWj2TQDGh2gl84Fp01cQqDU8v4iASCDaotHa3B8oA60ra4vDIcuE4buHVm9qVpT-6x_t6MXlpObbSk3Y9lE6lzgEba8F6XLbq6elANzqlygHIwaufmgLspNyprONWNQuJHHO7pqQXtxIpUJk6t6jKGLSX3kzQRtx7nC4H6bNoC95x2KW5toqG0eFSiTOw6LG3sPXwBE4iNAyHAAOk6tKqB8x'
HEADERS = headers = {"Authorization": "Bearer " + OAUTH, "Accept": "application/json"}
LONG_TERM_TRACKS = '6A6hpuDRkCsGoV2miFbzpU'
MID_TERM_TRACKS = '0w2PqY5nTBPJXwzTG6clLb'
SHORT_TERM_TRACKS = '5kkjaMkFKKkkB3zpJqImDR'
MIXED_TERM_TRACKS = '0N2EAZQtiPqekx6P4QmalX'

LAST_FM_API_KEY = 'c3c759ad5b06810beb776eb400d4dc8f'


def doGet(url, params={}, headers=HEADERS):
    get = requests.get(url, headers=headers, params=params)
    return json.loads(
        get.text)


def doPost(url, data={}, params={}, headers=HEADERS):
    post = requests.post(url, headers=headers, params=params, json=data)
    return json.loads(
        post.text)


def doDelete(url, data, params={}, headers=HEADERS):
    delete = requests.delete(url, headers=headers, params=params, json=data)
    return json.loads(
        delete.text)


def getTopTracks(term_interval):
    r = doGet('https://api.spotify.com/v1/me/top/tracks',
              {'limit': NO_TRACKS, 'time_range': term_interval})
    return r['items']


def getTopTracksIds(term):
    return set(map(lambda track: track['id'], getTopTracks(term)))


def getTopArtists():
    r = doGet('https://api.spotify.com/v1/me/top/artists',
              {'limit': NO_ARTISTS, 'time_range': 'long_term'})
    return r['items']


def getPlaylists():
    r = json.loads(requests.get('https://api.spotify.com/v1/me/playlists', headers=HEADERS,
                                params={'limit': 1, 'time_range': 'long_term'}).text)
    for playlist in r['items']:
        playlist['tracks'] = doGet(playlist['tracks']['href'])
        yield playlist


def getPlaylistTracks(id):
    request = doGet('https://api.spotify.com/v1/users//playlists/%s/tracks' % id)
    yield from request['items']
    while request['next']:
        request = doGet(request['next'])
        yield from request['items']


def getPlaylistTrackIds(id):
    return set(map(lambda track: track['track']['id'], getPlaylistTracks(id)))


def getAudioFeaturesForPlaylist(id):
    joint_ids = ','.join(getPlaylistTrackIds(id))
    audio_features = doGet('https://api.spotify.com/v1/audio-features', params={'ids': joint_ids})[
        'audio_features']
    yield from audio_features


def batched(collection, size):
    # TODO: better
    coll = list(collection)

    def gen():
        yield from coll

    generated = gen()
    for i in range((len(coll) // size) + 1):
        def partial_generator():
            for j in range(size):
                yield generated.__next__()

        yield partial_generator()


def deleteTracksFromPlaylist(playlistId, tracks):
    data = {}
    data['tracks'] = []
    for batch in batched(tracks, 100):
        for trackId in batch:
            data['tracks'].append({"uri": "spotify:track:%s" % trackId})
    return doDelete("https://api.spotify.com/v1/users//playlists/%s/tracks" % playlistId, data=data)


def batched_test():
    for batch in batched([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18], 5):
        print(list(batch))


def deleteAllTracksFromPlaylist(id):
    deleteTracksFromPlaylist(id, getPlaylistTrackIds(id))


def addTracksToPlaylist(playlist_id, trackIds):
    for batch in batched(trackIds, 50):
        doPost("https://api.spotify.com/v1/users//playlists/%s/tracks" % playlist_id,
               params={'uris': ','.join(map(lambda x: "spotify:track:" + x, batch))})


def modifyPlayList(id, trackList):
    old = getPlaylistTrackIds(id)
    new = trackList

    tracksToRemove = getDiff(old, new)
    while len(getDiff(old, new)) > 0:
        deleteTracksFromPlaylist(id, tracksToRemove)
        old = getPlaylistTrackIds(id)

    tracksToAdd = getDiff(new, old)
    addTracksToPlaylist(id, tracksToAdd)
    return tracksToRemove, tracksToAdd


def getDiff(old, new):
    tracksToRemove = []
    for track in old:
        if not track in new:
            tracksToRemove.append(track)
    return set(tracksToRemove)


def updateTopPlaylists():
    long = getTopTracksIds(LONG_TERM)
    print(modifyPlayList(LONG_TERM_TRACKS, long))
    mid = getTopTracksIds(MID_TERM)
    print(modifyPlayList(MID_TERM_TRACKS, mid))
    short = getTopTracksIds(SHORT_TERM)
    print(modifyPlayList(SHORT_TERM_TRACKS, short))
    print(modifyPlayList(MIXED_TERM_TRACKS, set(list(short) + list(mid) + list(long))))


def getTopLastFm():
    topTracks = doGet('http://ws.audioscrobbler.com/2.0',
                      params={'method': 'user.gettoptracks', 'user': 'lisek188', 'api_key': LAST_FM_API_KEY,
                              'format': 'json',
                              'limit': 250})
    for track in topTracks['toptracks']['track']:
        yield track['artist']['name'], track['name']


if __name__ == "__main__":
    for artist, track in getTopLastFm():
        get = doGet('https://api.spotify.com/v1/search',
                    params={'q': 'artist:%s track:%s' % (artist, track), 'type': 'track'})
        items = get['tracks']['items']
        if (len(items) > 0):
            print('Found: ' + items[0]['artists'][0]['name'] + " - " + items[0]['name'])
        else:
            print('Not found: ' + artist + " - " + track)
