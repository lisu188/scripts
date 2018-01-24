import json

import requests

OAUTH = 'BQC5KXUY1Zgxi-2A1q4a8SI6eW3iz7x0eJyRGw70frcjYX36IPsJ7w6FbeWv0jyKNv9JO0_xHIZldtncmvHDmKcvY-ytjSlz4RwZIBizR9pv6X_WK_mU1MW5ViNU9Vk9k4eoBlao-Sq56YhEDoFsy8uG5Q'

HEADERS = headers = {"Authorization": "Bearer " + OAUTH, "Accept": "application/json"}

if __name__ == "__main__":
    r = json.loads(requests.get('https://api.spotify.com/v1/me/top/tracks', headers=HEADERS).text)
    for artist in sorted(r['items'], key=lambda x: -x['popularity']):
        print(artist['name'], artist['popularity'])
    print()
    r = json.loads(requests.get('https://api.spotify.com/v1/me/top/artists', headers=HEADERS).text)
    for artist in sorted(r['items'], key=lambda x: -x['popularity']):
        print(artist['name'], artist['popularity'])
