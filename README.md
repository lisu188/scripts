# Scripts Collection

This repository contains a variety of personal utility scripts and small
experiments written over the years.  Most of the files are quick helpers in
Python or Bash for tasks such as media processing, repository management and
system maintenance.  A few subdirectories hold more focused experiments.

## Contents

### Python scripts
- `asd.py`
- `bitcoin.py`
- `build_aircrews.py`
- `clash.py`
- `clean_tags.py`
- `concat.py`
- `correct_tags.py`
- `directory_cipher.py` – encode a directory into a Base64 text file and restore it
- `download_fractals.py`
- `files.py`
- `flatten_subtitles.py`
- `format.py`
- `frame.py`
- `get_pi_address.py`
- `gui.py`
- `jardiff.py`
- `list_untagged.py`
- `load_signatures.py`
- `metrics.py`
- `mp3sort.py`
- `play.py`
- `plex.py`
- `run_tetris.py` – start a local server and open the offline 3D Tetris game
- `spotify.py`
- `stock.py`
- `update.py`
- `zutil.py`

### Shell scripts
- `backup.sh`
- `build_gemrb.sh`
- `configure_fedora.sh`
- `correct.sh`
- `piconnect.sh`
- `reset_author.sh`
- `runjava.sh`
- `ubuntu_setup_env.sh`

### Subdirectories
- `PyNeuro/` – early neural-network experiments.
- `image_recognition/` – helper scripts for TensorFlow image recognition.

## Base64 directory archives

`directory_cipher.py` packages a directory as ZIP and writes the ZIP data as
Base64 text. It uses only Python's standard library: no installation of
`cryptography` or other runtime packages is required. The original directory
remains unchanged.

**Base64 is not encryption.** Anyone with the `.b64` file can decode it and read
its contents; do not use this format to protect confidential data.

```bash
python directory_cipher.py encode ./my-folder ./my-folder.b64
python directory_cipher.py decode ./my-folder.b64 ./my-restored-folder
```

Hidden files, nested directories, binary files and empty directories are
preserved. Symlinks and special files are rejected rather than followed.
Existing output files/directories are never overwritten. File permissions and
modification times are not restored. The ZIP is temporarily stored on disk.

**Format change:** The previous version produced AES-encrypted backups whose
contents were then Base64-encoded. Those backups cannot be decoded with the
new Base64-only version. To restore an older encrypted backup, use the
[previous script](https://github.com/lisu188/scripts/blob/9bee6003921f825ab9bd526cd0c286242f1c5ee4/directory_cipher.py)
and its password and install `cryptography` for that older version.

Run `pytest -q tests/test_directory_cipher.py` to verify round trips and
failure handling.

## License

This project is licensed under the [MIT License](LICENSE).
