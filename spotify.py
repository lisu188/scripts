import json

import requests

SHORT_TERM = 'short_term'

MID_TERM = 'medium_term'

LONG_TERM = 'long_term'

# TODO: batch this
NO_TRACKS = 50
NO_ARTISTS = 50

OAUTH = 'BQDgzp0KAuMQLit-2VoVSA11KHv2DjToaTcCCdCeLTqKvNkyE7Hpop-SFrZ-Orpm_YjD8Qv1V3Przj4eLtZRdRHHptpe2uUmMucJVZzg8BBXpoLwnDpDMjcXCSkBT-Mq0euY40A6ycKMCFxm7wyAN5zFjDi2G4JX9zVWJQwC1blRj-4D9gUZ3v90hpcbwM6LAGjAIxKa3FIj2sj_2c0pHnN4MbV9s0JcDzL222_p7DvG2nifPoKVEdSOBxbFr1rANecUhzoHEWSbMy9l'
HEADERS = headers = {"Authorization": "Bearer " + OAUTH, "Accept": "application/json"}
LONG_TERM_TRACKS = '6A6hpuDRkCsGoV2miFbzpU'
MID_TERM_TRACKS = '0w2PqY5nTBPJXwzTG6clLb'
SHORT_TERM_TRACKS = '5kkjaMkFKKkkB3zpJqImDR'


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
    for track in sorted(r['items'], key=lambda x: -x['popularity']):
        yield track


def getTopTracksIds(term):
    for track in getTopTracks(term):
        yield track['id']


def getTopArtists():
    r = doGet('https://api.spotify.com/v1/me/top/artists',
              {'limit': NO_ARTISTS, 'time_range': 'long_term'})
    for artist in sorted(r['items'], key=lambda x: -x['popularity']):
        yield artist


def getPlaylists():
    r = json.loads(requests.get('https://api.spotify.com/v1/me/playlists', headers=HEADERS,
                                params={'limit': 1, 'time_range': 'long_term'}).text)
    for playlist in r['items']:
        playlist['tracks'] = doGet(playlist['tracks']['href'])
        yield playlist


def getPlaylistTracks(id):
    request = doGet('https://api.spotify.com/v1/users//playlists/%s/tracks' % id)
    for track in request['items']:
        yield track


def getPlaylistTrackIds(id):
    for track in getPlaylistTracks(id):
        yield track['track']['id']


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


if __name__ == "__main__":
    deleteAllTracksFromPlaylist(LONG_TERM_TRACKS)
    addTracksToPlaylist(LONG_TERM_TRACKS, getTopTracksIds(LONG_TERM))

    deleteAllTracksFromPlaylist(MID_TERM_TRACKS)
    addTracksToPlaylist(MID_TERM_TRACKS, getTopTracksIds(MID_TERM))

    deleteAllTracksFromPlaylist(SHORT_TERM_TRACKS)
    addTracksToPlaylist(SHORT_TERM_TRACKS, getTopTracksIds(SHORT_TERM))

    for playlist in getPlaylists():
        print(list(getAudioFeaturesForPlaylist(playlist['id'])))
