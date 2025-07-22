# Personal Script Collection

This repository contains a variety of small utilities written mostly in Python with a few shell scripts. They were created for personal use and cover tasks ranging from media file management to small developer helpers.

## Dependencies

Most scripts require Python 3.6+ and a few third‑party packages. The quickest way to install the common modules is:

```bash
pip install mutagen requests pygal jsonpickle tensorflow tensorflow-hub
```

Some scripts rely on external tools such as `mp3gain`, `xmms` or `sshpass`. Make sure they are available in your `$PATH` when running the relevant utilities.

## Usage Overview

Below is a non‑exhaustive list of the more frequently used scripts.

### mp3sort.py
Normalizes and organizes MP3 files. It adjusts volume using `mp3gain`, cleans ID3 tags and moves files into an `Artist/Album/Title.mp3` directory structure.

```bash
python3 mp3sort.py /path/to/source /path/to/output
```

### clean_tags.py / correct_tags.py / list_untagged.py
Tools for cleaning or generating ID3 tags in MP3 collections. Each script operates on directories passed on the command line.

### flatten_subtitles.py
Converts `.txt` subtitle files to `.srt` and replaces Polish characters with ASCII equivalents.

```bash
python3 flatten_subtitles.py /directory/with/subtitles
```

### git_log_commits_monthly.bash
Produces a summary of commits for a given month which can be used when filling in time reports.

```bash
bash git_log_commits_monthly.bash 2023-09 --all-branches
```

### update.py
Runs `git pull` and `svn update` across predefined repositories.

```bash
python3 update.py
```

### bitcoin.py
Downloads Bitcoin price history and performs a very simple EMA based trading simulation. Generates an SVG chart in the current directory.

```bash
python3 bitcoin.py
```

### image_recognition/
Scripts for training an image classifier using TensorFlow. See `image_recognition/train.sh` for an example workflow which downloads GIFs, expands them into frames and trains a network using TensorFlow Hub.

## Running Tests

This project does not include automated tests. Execute individual scripts directly as demonstrated above.

