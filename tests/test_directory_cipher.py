import base64
import io
import os
import stat
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from directory_cipher import _extract_archive, decode_directory, encode_directory


def test_round_trip_nested_unicode_binary_and_empty_directories(tmp_path):
    source = tmp_path / "źródło"
    (source / "nested" / "empty").mkdir(parents=True)
    (source / ".hidden").write_text("hidden", encoding="utf-8")
    (source / "nested" / "zażółć.txt").write_text("żółw 🐢", encoding="utf-8")
    (source / "binary.bin").write_bytes(os.urandom(1024 * 1024 + 137))
    encoded = tmp_path / "backup.b64"
    restored = tmp_path / "restored"

    encode_directory(source, encoded)
    decoded = base64.b64decode(encoded.read_bytes())
    assert decoded.startswith(b"PK\x03\x04")
    with zipfile.ZipFile(io.BytesIO(decoded)) as archive:
        assert archive.read("nested/zażółć.txt") == "żółw 🐢".encode()
    decode_directory(encoded, restored)

    assert (restored / "nested" / "empty").is_dir()
    assert (restored / ".hidden").read_text(encoding="utf-8") == "hidden"
    assert (restored / "nested" / "zażółć.txt").read_text(encoding="utf-8") == (
        "żółw 🐢"
    )
    assert (restored / "binary.bin").read_bytes() == (source / "binary.bin").read_bytes()


def test_empty_directory(tmp_path):
    source = tmp_path / "empty"
    source.mkdir()
    encoded = tmp_path / "empty.b64"
    restored = tmp_path / "empty-restored"
    encode_directory(source, encoded)
    decode_directory(encoded, restored)
    assert restored.is_dir()
    assert list(restored.iterdir()) == []


def test_existing_encoded_output_is_not_overwritten(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    encoded = tmp_path / "existing.b64"
    encoded.write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        encode_directory(source, encoded)
    assert encoded.read_bytes() == b"keep"


def test_existing_restore_directory_is_not_overwritten(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    encoded = tmp_path / "archive.b64"
    encode_directory(source, encoded)
    target = tmp_path / "restored"
    target.mkdir()
    with pytest.raises(FileExistsError):
        decode_directory(encoded, target)
    assert list(target.iterdir()) == []


@pytest.mark.parametrize("data", [b"!!!not base64!!!", b"", b"AAA", b"AAAA=AAA"])
def test_invalid_base64(tmp_path, data):
    encoded = tmp_path / "invalid.b64"
    encoded.write_bytes(data)
    with pytest.raises(ValueError, match="Invalid Base64"):
        decode_directory(encoded, tmp_path / "target")
    assert not (tmp_path / "target").exists()


def test_invalid_zip(tmp_path):
    encoded = tmp_path / "invalid.b64"
    encoded.write_bytes(base64.b64encode(b"This is not a ZIP file"))
    target = tmp_path / "target"
    with pytest.raises(zipfile.BadZipFile):
        decode_directory(encoded, target)
    assert not target.exists()


def test_old_encrypted_format_rejected(tmp_path):
    encoded = tmp_path / "encrypted.b64"
    encoded.write_bytes(base64.b64encode(b"DIRB64\x01" + b"data"))
    target = tmp_path / "target"
    with pytest.raises(ValueError, match="old AES-encrypted format"):
        decode_directory(encoded, target)
    assert not target.exists()


@pytest.mark.parametrize("name", ["../escape.txt", "/absolute", "folder/../escape", "folder\\..\\escape.txt"])
def test_archive_path_traversal_rejected(tmp_path, name):
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as handle:
        handle.writestr(name, "evil")
    target = tmp_path / "target"
    target.mkdir()
    with pytest.raises(ValueError, match="Unsafe archive path"):
        _extract_archive(archive, target)
    assert not (tmp_path / "escape.txt").exists()


def test_archive_symlink_rejected(tmp_path):
    archive = tmp_path / "bad.zip"
    info = zipfile.ZipInfo("link")
    info.create_system = 3
    info.external_attr = (stat.S_IFLNK | 0o777) << 16
    with zipfile.ZipFile(archive, "w") as handle:
        handle.writestr(info, "/outside")
    target = tmp_path / "target"
    target.mkdir()
    with pytest.raises(ValueError, match="Unsupported archive entry"):
        _extract_archive(archive, target)


def test_source_symlink_rejected(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    try:
        (source / "linked").symlink_to(tmp_path, target_is_directory=True)
    except OSError:
        pytest.skip("Creating symlinks is unsupported on this platform")
    with pytest.raises(ValueError, match="Symlinks"):
        encode_directory(source, tmp_path / "archive.b64")
    assert not (tmp_path / "archive.b64").exists()


def test_cli_round_trip(tmp_path):
    script = Path(__file__).resolve().parents[1] / "directory_cipher.py"
    source = tmp_path / "input"
    source.mkdir()
    (source / "hello.txt").write_text("hello")
    encoded = tmp_path / "encoded.b64"
    restored = tmp_path / "output"
    for action, inp, out in (("encode", source, encoded), ("decode", encoded, restored)):
        subprocess.run(
            [sys.executable, str(script), action, str(inp), str(out)],
            check=True,
            capture_output=True,
        )
    assert (restored / "hello.txt").read_text() == "hello"


def test_decode_unwrapped_base64(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "data.txt").write_text("hello")
    encoded = tmp_path / "archive.b64"
    encode_directory(source, encoded)
    encoded.write_bytes(b"".join(encoded.read_bytes().split()))
    decoded = tmp_path / "result"
    decode_directory(encoded, decoded)
    assert (decoded / "data.txt").read_text() == "hello"


def test_invalid_zip_path_does_not_escape_target(tmp_path):
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as handle:
        handle.writestr("../escape.txt", "bad")
    encoded = tmp_path / "bad.b64"
    encoded.write_bytes(base64.b64encode(archive.read_bytes()))
    output = tmp_path / "restored"
    with pytest.raises(ValueError, match="Unsafe archive path"):
        decode_directory(encoded, output)
    assert not output.exists()
    assert not (tmp_path / "escape.txt").exists()
