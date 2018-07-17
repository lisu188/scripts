import json

import requests

SHORT_TERM = 'short_term'

MID_TERM = 'medium_term'

LONG_TERM = 'long_term'

# TODO: batch this
NO_TRACKS = 50
NO_ARTISTS = 50

OAUTH = 'BQDiAzGM6su0e9z01dLPNhv2KUHatNXccVQne54GFp7uGu7HpkvUjLy7dv8B9Cleo0-Uaie6SLY295EwMzT6BrdChlawW6Ow0IXoQHj0Au2kS1ubXdFa-Xg28bol2WyehCEUNYO5qApgtkOxAxI7yZQO7D6E54aZKdei5Yl-x5gh2pNZg0rMRfHygXbne1gL7U6ngUlOY0XrT4jWqGpIVNAXYkQa4BhJHsna1izXt_YQ-7KTR7a4ewkU487fQnSkw2ranbzUCk_IV2CY'
HEADERS = headers = {"Authorization": "Bearer " + OAUTH, "Accept": "application/json"}
LONG_TERM_TRACKS = '6A6hpuDRkCsGoV2miFbzpU'
MID_TERM_TRACKS = '0w2PqY5nTBPJXwzTG6clLb'
SHORT_TERM_TRACKS = '5kkjaMkFKKkkB3zpJqImDR'
MIXED_TERM_TRACKS = '0N2EAZQtiPqekx6P4QmalX'


def doGet(url, params={}):
    return json.loads(
        requests.get(url, headers=HEADERS,
                     params=params).text)


def doPost(url, data={}, params={}):
    return json.loads(
        requests.post(url, headers=HEADERS,
                      params=params, json=data).text)


def doDelete(url, data, params={}, ):
    return json.loads(
        requests.delete(url, headers=HEADERS,
                        params=params, json=data).text)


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


if __name__ == "__main__":
    long = getTopTracksIds(LONG_TERM)
    print(modifyPlayList(LONG_TERM_TRACKS, long))

    mid = getTopTracksIds(MID_TERM)
    print(modifyPlayList(MID_TERM_TRACKS, mid))

    short = getTopTracksIds(SHORT_TERM)
    print(modifyPlayList(SHORT_TERM_TRACKS, short))

    print(modifyPlayList(MIXED_TERM_TRACKS, set(list(short) + list(mid) + list(long))))
