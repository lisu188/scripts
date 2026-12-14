# Unit Test Proposal

This document outlines suggested unit tests for each script and module in the repository. The goal is to provide guidance for future test development.

## Python scripts

### `asd.py`
- Mock `ctypes.windll` to simulate cursor movement.
- Test `get_screen_size` returns tuple of two integers.
- Test `smooth_move_mouse` calls `move_mouse` expected number of times.

### `bitcoin.py`
- Test `ema` calculation against known values.
- Mock `pygal.Line` to verify `chart` adds series and renders file.
- For the main block: mock network requests to return fixed data and check final balance output.

### `build_aircrews.py`
- Test `get_list_type` returns the type of first element.
- Test `get_jvm_opt`, `get_opt`, and `get_cp` build correct command-line strings.
- Use `unittest.mock` to patch `subprocess.check_call` and verify expected arguments are built in `ARGS`.

### `clash.py`
- Test `bits` generator yields expected bit sequence for known bytes.
- For `Player`, `Stack`, `Unit`, `Game` classes, create sample bytearrays and verify attributes are parsed and saved correctly.
- Test `Tile.save` (if implemented) writes data back to stream consistently.

### `clean_tags.py`
- Mock filesystem and `mutagen.easyid3.EasyID3` to ensure tags are updated without touching disk.
- Verify files with `.mp3` extension are processed.

### `concat.py`
- Test combining given file contents into output file using temporary directories.

### `correct_tags.py`
- Similar to `clean_tags.py`: mock `EasyID3` to ensure tags are set based on file path.

### `download_fractals.py`
- Mock network calls (`requests.get`) and ensure images are saved to disk with expected names.

### `files.py`
- Existing tests cover `to_eng`. Add tests for `get_size` using temporary directory trees.
- For `main`, use `tmp_path` to create directories/files and capture printed output.

### `flatten_subtitles.py`
- Existing tests cover `replace`. Add integration test that processes temporary `.txt` and `.srt` files and verifies replacements and deletions.

### `format.py`
- Test `sortHeader` by supplying temporary header file with unsorted includes.
- Test `formatJson` formats JSON content correctly and handles invalid JSON gracefully.
- Test `formatPython` calls `py_compile` and `check` for each file.

### `frame.py`
- Use temporary RGBA images to verify that the watermark is resized and alpha-composited; verify CLI output and missing-file handling.

### `get_pi_address.py`
- Mock ping and SSH subprocess calls; verify the configured network is required and password authentication is never attempted.

### `gui.py`
- Use `unittest.mock` to patch `tkinter` widgets and simulate button click calling `callback`.

### `jardiff.py`
- Test diff generation between two small JAR/ZIP files using temporary archives.

### `list_untagged.py`
- Mock filesystem search and `mutagen.easyid3.EasyID3` to return tracks missing tags.

### `load_signatures.py`
- Mock `requests.get` and `zipfile.ZipFile` to verify files are downloaded and extracted correctly.

### `metrics.py`
- Mock `subprocess.run` to return predefined JSON for GitHub API responses.
- Verify `get_user_prs`, `get_pr_comment_count`, and `process_user` compute averages as expected.

### `mp3sort.py`
- Use temporary directories with sample MP3 files; mock `EasyID3` and `Popen` for normalization steps.
- Test `PathNormalizer.normalize_name` sanitizes characters properly.

### `play.py`
- If this script interfaces with an audio player, mock subprocess calls and ensure playlists are built correctly.

### `plex.py`
- Mock `requests` or network interactions to test playlist fetch and processing logic.

### `reset_author.sh`, `runjava.sh`, `build_gemrb.sh`, etc.
- For shell scripts, use `subprocess` with a test shell environment to verify expected commands are invoked.

### `spotify.py`
- Mock all `requests` calls. Test helpers like `batched`, `getDiff`, and playlist modification functions.

### `stock.py`
- Test configuration loading and stock lookup functions with a temporary file based on `stock.example.json`.

### `update.py`
- Mock network requests and subprocess calls to ensure update workflow executes expected commands.

### `zutil.py`
- Existing tests cover `getFileList`. Add cases with multiple extensions and nested directories.

## Image recognition package

### `compare_vectors.py`
- Test vector comparison functions on small sample arrays.

### `explode_gifs.py`, `explode_webm/mp4` in `label.py`
- Mock `subprocess.check_output` and filesystem operations to verify frames are extracted.

### `find_duplicates.py`
- Test duplicate detection using temporary image files with identical content.

### `label.py` and `label_image.py`
- Mock TensorFlow or external commands to return fake recognition results and test parsing logic.

### `remove_exploded_gifs.py`
- Test that it deletes temporary directories after processing.

### `retrain.py`
- Mock TensorFlow training invocation and verify command-line arguments built correctly.

### `unique_files.py`
- Test MD5 calculation and filtering duplicates with controlled sample data.

## Shell scripts

For scripts like `backup.sh`, `configure_fedora.sh`, `piconnect.sh`, `ubuntu_setup_env.sh` and others:
- Use a temporary shell environment with mocked commands to ensure the script exits successfully and invokes expected utilities with proper arguments.

## HTML and data files

`snake.html` and the sanitized example JSON files can be used as fixtures where appropriate. Personal local configuration files must never be committed.

## Existing tests

The repository already contains tests for `files.py`, `flatten_subtitles.py`, and `zutil.py` in the `tests` directory. These should be retained and extended as suggested above.



## Public-readiness regression checks

- Verify `spotify.py` batches complete and partial track lists without network access.
- Verify `stock.py` reads only a selected local configuration file and reports a missing file clearly.
- Mock Raspberry Pi ping/SSH probes and assert discovery uses batch-mode key authentication only.
- Verify `frame.py` alpha-composites user-supplied images without relying on bundled sample assets.
- Verify `prepare_public_history.sh` refuses non-bare repositories and requires explicit history-rewrite confirmation before changing refs.
- Scan all branches and tags for credentials, personal configuration, internal service URLs, and unlicensed assets before changing repository visibility.
