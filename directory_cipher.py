import argparse
import base64
import binascii
import getpass
import os
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAGIC = b"DIRB64\x01"
SALT_SIZE = 16
NONCE_SIZE = 12
TAG_SIZE = 16
CHUNK_SIZE = 1024 * 1024
BASE64_CHUNK_SIZE = 3 * 65536
BASE64_LINE_SIZE = BASE64_CHUNK_SIZE * 4 // 3


def _derive_key(password: str, salt: bytes) -> bytes:
    if not password:
        raise ValueError("Password must not be empty")
    return Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(
        password.encode("utf-8")
    )


def _archive_directory(source: Path, archive_path: Path) -> None:
    if source.is_symlink() or not source.is_dir():
        raise ValueError(f"Not a regular directory: {source}")
    with zipfile.ZipFile(
        archive_path, "w", compression=zipfile.ZIP_DEFLATED, allowZip64=True
    ) as archive:
        for path in sorted(source.rglob("*")):
            mode = path.lstat().st_mode
            if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                raise ValueError(f"Symlinks and special files are not supported: {path}")
            relative = path.relative_to(source).as_posix()
            archive.write(path, arcname=relative)


def _encrypt_archive(archive_path: Path, encrypted_path: Path, password: str) -> None:
    salt = os.urandom(SALT_SIZE)
    nonce = os.urandom(NONCE_SIZE)
    header = MAGIC + salt + nonce
    encryptor = Cipher(
        algorithms.AES(_derive_key(password, salt)), modes.GCM(nonce)
    ).encryptor()
    encryptor.authenticate_additional_data(header)
    with archive_path.open("rb") as source, encrypted_path.open("wb") as output:
        output.write(header)
        while chunk := source.read(CHUNK_SIZE):
            output.write(encryptor.update(chunk))
        output.write(encryptor.finalize())
        output.write(encryptor.tag)


def _encode_base64(encrypted_path: Path, output_path: Path) -> None:
    with encrypted_path.open("rb") as source, output_path.open("xb") as output:
        try:
            while chunk := source.read(BASE64_CHUNK_SIZE):
                output.write(base64.b64encode(chunk) + b"\n")
        except BaseException:
            output.close()
            output_path.unlink()
            raise


def encrypt_directory(source: Path, output: Path, password: str) -> None:
    source = Path(source)
    output = Path(output)
    if not source.is_dir() or source.is_symlink():
        raise ValueError(f"Not a regular directory: {source}")
    if not output.parent.is_dir():
        raise ValueError(f"Output parent directory does not exist: {output.parent}")
    with tempfile.TemporaryDirectory(prefix="directory-cipher-") as temporary:
        archive_path = Path(temporary) / "directory.zip"
        encrypted_path = Path(temporary) / "encrypted.bin"
        _archive_directory(source, archive_path)
        _encrypt_archive(archive_path, encrypted_path, password)
        _encode_base64(encrypted_path, output)


def _decode_base64(input_path: Path, decoded_path: Path) -> None:
    with input_path.open("rb") as source, decoded_path.open("wb") as output:
        while line := source.readline(BASE64_LINE_SIZE + 3):
            if len(line) > BASE64_LINE_SIZE + 2:
                raise ValueError("Base64 input line is too long")
            value = line.rstrip(b"\r\n")
            if not value:
                raise ValueError("Base64 input contains an empty line")
            try:
                output.write(base64.b64decode(value, validate=True))
            except binascii.Error as error:
                raise ValueError("Invalid Base64 input") from error


def _decrypt_archive(encrypted_path: Path, archive_path: Path, password: str) -> None:
    header_size = len(MAGIC) + SALT_SIZE + NONCE_SIZE
    with encrypted_path.open("rb") as source:
        if source.seek(0, os.SEEK_END) < header_size + TAG_SIZE:
            raise ValueError("Encrypted file is truncated")
        source.seek(-TAG_SIZE, os.SEEK_END)
        tag = source.read(TAG_SIZE)
        source.seek(0)
        header = source.read(header_size)
        if not header.startswith(MAGIC):
            raise ValueError("Unrecognized encrypted file format")
        salt = header[len(MAGIC) : len(MAGIC) + SALT_SIZE]
        nonce = header[-NONCE_SIZE:]
        remaining = source.seek(0, os.SEEK_END) - header_size - TAG_SIZE
        source.seek(header_size)
        decryptor = Cipher(
            algorithms.AES(_derive_key(password, salt)), modes.GCM(nonce, tag)
        ).decryptor()
        decryptor.authenticate_additional_data(header)
        with archive_path.open("wb") as output:
            while remaining:
                chunk = source.read(min(CHUNK_SIZE, remaining))
                if not chunk:
                    raise ValueError("Encrypted file is truncated")
                output.write(decryptor.update(chunk))
                remaining -= len(chunk)
            try:
                output.write(decryptor.finalize())
            except InvalidTag as error:
                raise ValueError("Wrong password or encrypted file has been modified") from error


def _extract_archive(archive_path: Path, target: Path) -> None:
    with zipfile.ZipFile(archive_path) as archive:
        for item in archive.infolist():
            name = item.filename
            components = name.rstrip("/").split("/")
            if (
                not name
                or name.startswith("/")
                or "\\" in name
                or any(component in ("", ".", "..") for component in components)
                or (
                    os.name == "nt"
                    and any(":" in component for component in components)
                )
            ):
                raise ValueError(f"Unsafe archive path: {name!r}")
            mode = stat.S_IFMT(item.external_attr >> 16)
            if mode not in (0, stat.S_IFREG, stat.S_IFDIR):
                raise ValueError(f"Unsupported archive entry: {name!r}")
            destination = target.joinpath(*components)
            if item.is_dir():
                if mode == stat.S_IFREG:
                    raise ValueError(f"Invalid directory entry: {name!r}")
                destination.mkdir(parents=True, exist_ok=True)
            else:
                if mode == stat.S_IFDIR:
                    raise ValueError(f"Invalid file entry: {name!r}")
                destination.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(item) as source, destination.open("xb") as output:
                    shutil.copyfileobj(source, output, CHUNK_SIZE)


def decrypt_directory(source: Path, output: Path, password: str) -> None:
    source = Path(source)
    output = Path(output)
    if not source.is_file():
        raise ValueError(f"Not a file: {source}")
    if not output.parent.is_dir():
        raise ValueError(f"Output parent directory does not exist: {output.parent}")
    if os.path.lexists(output):
        raise FileExistsError(f"Output path already exists: {output}")
    with tempfile.TemporaryDirectory(
        prefix="directory-cipher-", dir=output.parent
    ) as temporary:
        decoded_path = Path(temporary) / "decoded.bin"
        archive_path = Path(temporary) / "directory.zip"
        stage = Path(temporary) / "restored"
        _decode_base64(source, decoded_path)
        _decrypt_archive(decoded_path, archive_path, password)
        stage.mkdir()
        _extract_archive(archive_path, stage)
        if os.path.lexists(output):
            raise FileExistsError(f"Output path already exists: {output}")
        stage.rename(output)


def _read_password(action: str) -> str:
    password = os.environ.get("DIRECTORY_CIPHER_PASSWORD")
    if password is None:
        password = getpass.getpass("Password: ")
        if action == "encrypt" and password != getpass.getpass("Confirm password: "):
            raise ValueError("Passwords do not match")
    if not password:
        raise ValueError("Password must not be empty")
    return password


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Encrypt a directory into a password-protected Base64 file, or restore it"
    )
    subparsers = parser.add_subparsers(dest="action", required=True)
    for action in ("encrypt", "decrypt"):
        command = subparsers.add_parser(action)
        command.add_argument("source", type=Path)
        command.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        password = _read_password(args.action)
        if args.action == "encrypt":
            encrypt_directory(args.source, args.output, password)
        else:
            decrypt_directory(args.source, args.output, password)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"{args.action.capitalize()}ed: {args.output}")


if __name__ == "__main__":
    main()
