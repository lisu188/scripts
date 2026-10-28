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
- `directory_cipher.py` – password-encrypt a directory to Base64 and restore it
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

## Password-protected Base64 directory backups

`directory_cipher.py` creates one Base64 text file from a directory, including
hidden files, nested paths, binary data, and empty directories. It first packages
the directory as ZIP, then encrypts it with AES-256-GCM. The AES key comes from
the password using scrypt (N=32768, r=8, p=1), with a fresh random 16-byte salt
and 12-byte nonce for each backup. Base64 is an output encoding, **not** the
encryption mechanism.

```bash
python -m pip install -r requirements-directory-cipher.txt
python directory_cipher.py encrypt ./my-folder ./my-folder.b64
python directory_cipher.py decrypt ./my-folder.b64 ./my-restored-folder
```

The script prompts for a password (and confirmation when encrypting). For
non-interactive use, set `DIRECTORY_CIPHER_PASSWORD` in the environment; do not
put passwords into shell command arguments. Keep the password safe: there is no
password recovery. The original source is not deleted, and the script refuses to
overwrite an existing output file or directory.

Symlinks and special files are rejected rather than followed. File permissions
and modification times are not restored. A plaintext ZIP is temporarily written
to disk during encryption and decryption; avoid using this utility on machines
where temporary plaintext files are unacceptable. Decryption verifies the GCM
authentication tag before extracting anything. The binary format inside Base64
is `DIRB64\x01` + salt (16 bytes) + nonce (12 bytes) + ciphertext + GCM tag
(16 bytes).

Run `pytest -q tests/test_directory_cipher.py` to check round trips and
failure handling.

## License

This project is licensed under the [MIT License](LICENSE).
