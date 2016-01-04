from urllib.request import urlretrieve
import os

def download(url,name):
    urlretrieve(url,name)

for i in range(1,75):
    url="http://www.beautifulfractals.com/wp-content/uploads/"+"%05d"%i+"-1920x1200.jpg"
    download(url,"FRAKTAL%05d.jpg"%i)
