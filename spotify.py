import json
import os
from itertools import islice

import requests


SHORT_TERM = "short_term"
MID_TERM = "medium_term"
LONG_TERM = "long_term"
NO_TRACKS = 50
NO_ARTISTS = 50


def required_env(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Set the {name} environment variable.")
    return value


def spotify_headers():
    return {
        "Authorization": f"Bearer {required_env('SPOTIFY_ACCESS_TOKEN')}",
        "Accept": "application/json",
    }


def doGet(url, params=None, headers=None):
    if headers is None:
        headers = spotify_headers() if url.startswith("https://api.spotify.com/") else {"Accept": "application/json"}
    response = requests.get(url, headers=headers, params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def doPost(url, data=None, params=None, headers=None):
    response = requests.post(
        url,
        headers=headers or spotify_headers(),
        params=params,
        json=data,
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def doDelete(url, data=None, params=None, headers=None):
    response = requests.delete(
        url,
        headers=headers or spotify_headers(),
        params=params,
        json=data,
        timeout=30,
    )
    response.raise_for_status()
    return response.json() if response.content else {}


def getTopTracks(term_interval):
    return doGet(
        "https://api.spotify.com/v1/me/top/tracks",
        {"limit": NO_TRACKS, "time_range": term_interval},
    )["items"]


def getTopTracksIds(term):
    return {track["id"] for track in getTopTracks(term)}


def getTopArtists():
    return doGet(
        "https://api.spotify.com/v1/me/top/artists",
        {"limit": NO_ARTISTS, "time_range": "long_term"},
    )["items"]


def getPlaylists():
    response = doGet("https://api.spotify.com/v1/me/playlists", {"limit": 50})
    for playlist in response["items"]:
        playlist["tracks"] = doGet(playlist["tracks"]["href"])
        yield playlist


def getPlaylistTracks(playlist_id):
    response = doGet(f"https://api.spotify.com/v1/playlists/{playlist_id}/tracks")
    yield from response["items"]
    while response.get("next"):
        response = doGet(response["next"])
        yield from response["items"]


def getPlaylistTrackIds(playlist_id):
    return {item["track"]["id"] for item in getPlaylistTracks(playlist_id)}


def getAudioFeaturesForPlaylist(playlist_id):
    joint_ids = ",".join(getPlaylistTrackIds(playlist_id))
    audio_features = doGet(
        "https://api.spotify.com/v1/audio-features",
        {"ids": joint_ids},
    )["audio_features"]
    yield from audio_features


def batched(collection, size):
    if size < 1:
        raise ValueError("Batch size must be positive.")
    iterator = iter(collection)
    while True:
        batch = list(islice(iterator, size))
        if not batch:
            return
        yield batch


def deleteTracksFromPlaylist(playlist_id, tracks):
    for batch in batched(tracks, 100):
        data = {"tracks": [{"uri": f"spotify:track:{track_id}"} for track_id in batch]}
        doDelete(f"https://api.spotify.com/v1/playlists/{playlist_id}/tracks", data=data)


def batched_test():
    for batch in batched(range(1, 19), 5):
        print(batch)


def deleteAllTracksFromPlaylist(playlist_id):
    deleteTracksFromPlaylist(playlist_id, getPlaylistTrackIds(playlist_id))


def addTracksToPlaylist(playlist_id, track_ids):
    for batch in batched(track_ids, 50):
        doPost(
            f"https://api.spotify.com/v1/playlists/{playlist_id}/tracks",
            data={"uris": [f"spotify:track:{track_id}" for track_id in batch]},
        )


def modifyPlayList(playlist_id, track_list):
    old = getPlaylistTrackIds(playlist_id)
    new = set(track_list)
    tracks_to_remove = old - new
    if tracks_to_remove:
        deleteTracksFromPlaylist(playlist_id, tracks_to_remove)
    tracks_to_add = new - old
    if tracks_to_add:
        addTracksToPlaylist(playlist_id, tracks_to_add)
    return tracks_to_remove, tracks_to_add


def getDiff(old, new):
    return set(old) - set(new)


def updateTopPlaylists():
    long = getTopTracksIds(LONG_TERM)
    print(modifyPlayList(required_env("SPOTIFY_LONG_TERM_PLAYLIST_ID"), long))
    mid = getTopTracksIds(MID_TERM)
    print(modifyPlayList(required_env("SPOTIFY_MID_TERM_PLAYLIST_ID"), mid))
    short = getTopTracksIds(SHORT_TERM)
    print(modifyPlayList(required_env("SPOTIFY_SHORT_TERM_PLAYLIST_ID"), short))
    mixed = short | mid | long
    print(modifyPlayList(required_env("SPOTIFY_MIXED_TERM_PLAYLIST_ID"), mixed))


def getTopLastFm():
    top_tracks = doGet(
        "https://ws.audioscrobbler.com/2.0",
        params={
            "method": "user.gettoptracks",
            "user": required_env("LASTFM_USERNAME"),
            "api_key": required_env("LASTFM_API_KEY"),
            "format": "json",
            "limit": 250,
        },
    )
    for track in top_tracks["toptracks"]["track"]:
        yield track["artist"]["name"], track["name"]


if __name__ == "__main__":
    for artist, track in getTopLastFm():
        result = doGet(
            "https://api.spotify.com/v1/search",
            params={"q": f"artist:{artist} track:{track}", "type": "track"},
        )
        items = result["tracks"]["items"]
        if items:
            print(f"Found: {items[0]['artists'][0]['name']} - {items[0]['name']}")
        else:
            print(f"Not found: {artist} - {track}")
