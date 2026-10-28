import base64
import os
import stat
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from directory_cipher import _extract_archive, decrypt_directory, encrypt_directory


def test_round_trip_nested_unicode_binary_and_empty_directories(tmp_path):
    source = tmp_path / "źródło"
    (source / "nested" / "empty").mkdir(parents=True)
    (source / ".hidden").write_text("hidden", encoding="utf-8")
    (source / "nested" / "zażółć.txt").write_text("żółw 🐢", encoding="utf-8")
    (source / "binary.bin").write_bytes(os.urandom(1024 * 1024 + 137))
    encrypted = tmp_path / "backup.b64"
    restored = tmp_path / "restored"

    encrypt_directory(source, encrypted, "correct horse battery staple")
    assert encrypted.read_bytes().startswith(b"RElSQjY0")
    decrypt_directory(encrypted, restored, "correct horse battery staple")

    assert (restored / "nested" / "empty").is_dir()
    assert (restored / ".hidden").read_text(encoding="utf-8") == "hidden"
    assert (restored / "nested" / "zażółć.txt").read_text(encoding="utf-8") == (
        "żółw 🐢"
    )
    assert (restored / "binary.bin").read_bytes() == (source / "binary.bin").read_bytes()


def test_empty_directory(tmp_path):
    source = tmp_path / "empty"
    source.mkdir()
    encrypted = tmp_path / "empty.b64"
    restored = tmp_path / "empty-restored"
    encrypt_directory(source, encrypted, "password")
    decrypt_directory(encrypted, restored, "password")
    assert restored.is_dir()
    assert list(restored.iterdir()) == []


def test_wrong_password_cannot_create_output(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "private.txt").write_text("private")
    encrypted = tmp_path / "protected.b64"
    encrypt_directory(source, encrypted, "right")
    target = tmp_path / "restored"
    with pytest.raises(ValueError, match="Wrong password"):
        decrypt_directory(encrypted, target, "wrong")
    assert not target.exists()


def test_tampered_archive_cannot_create_output(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    encrypted = tmp_path / "protected.b64"
    encrypt_directory(source, encrypted, "password")
    data = bytearray(base64.b64decode(encrypted.read_bytes()))
    data[-20] ^= 1
    encrypted.write_bytes(base64.b64encode(data))
    target = tmp_path / "restored"
    with pytest.raises(ValueError, match="modified"):
        decrypt_directory(encrypted, target, "password")
    assert not target.exists()


def test_existing_encrypted_output_is_not_overwritten(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    encrypted = tmp_path / "existing.b64"
    encrypted.write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        encrypt_directory(source, encrypted, "password")
    assert encrypted.read_bytes() == b"keep"


def test_existing_restore_directory_is_not_overwritten(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    encrypted = tmp_path / "protected.b64"
    encrypt_directory(source, encrypted, "password")
    target = tmp_path / "restored"
    target.mkdir()
    with pytest.raises(FileExistsError):
        decrypt_directory(encrypted, target, "password")
    assert list(target.iterdir()) == []


def test_invalid_base64(tmp_path):
    encrypted = tmp_path / "invalid.b64"
    encrypted.write_bytes(b"!!!not base64!!!")
    with pytest.raises(ValueError, match="Invalid Base64"):
        decrypt_directory(encrypted, tmp_path / "target", "password")
    assert not (tmp_path / "target").exists()


@pytest.mark.parametrize("name", ["../escape.txt", "/absolute", "folder/../escape", "folder\\evil"])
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
        encrypt_directory(source, tmp_path / "protected.b64", "password")
    assert not (tmp_path / "protected.b64").exists()


def test_cli_round_trip(tmp_path):
    script = Path(__file__).resolve().parents[1] / "directory_cipher.py"
    source = tmp_path / "input"
    source.mkdir()
    (source / "hello.txt").write_text("hello")
    encrypted = tmp_path / "encrypted.b64"
    restored = tmp_path / "output"
    env = {**os.environ, "DIRECTORY_CIPHER_PASSWORD": "test password"}
    for action, inp, out in (("encrypt", source, encrypted), ("decrypt", encrypted, restored)):
        subprocess.run(
            [sys.executable, str(script), action, str(inp), str(out)],
            env=env,
            check=True,
            capture_output=True,
        )
    assert (restored / "hello.txt").read_text() == "hello"
