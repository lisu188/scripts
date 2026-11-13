import argparse
import base64
import binascii
import os
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path

CHUNK_SIZE = 1024 * 1024
BASE64_CHUNK_SIZE = 3 * 65536
OLD_ENCRYPTED_MAGIC = b"DIRB64\x01"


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


def _encode_base64(archive_path: Path, output_path: Path) -> None:
    with archive_path.open("rb") as source, output_path.open("xb") as output:
        try:
            while chunk := source.read(BASE64_CHUNK_SIZE):
                output.write(base64.b64encode(chunk) + b"\n")
        except BaseException:
            output.close()
            output_path.unlink()
            raise


def encode_directory(source: Path, output: Path) -> None:
    source = Path(source)
    output = Path(output)
    if not source.is_dir() or source.is_symlink():
        raise ValueError(f"Not a regular directory: {source}")
    if not output.parent.is_dir():
        raise ValueError(f"Output parent directory does not exist: {output.parent}")
    with tempfile.TemporaryDirectory(prefix="directory-base64-") as temporary:
        archive_path = Path(temporary) / "directory.zip"
        _archive_directory(source, archive_path)
        _encode_base64(archive_path, output)


def _decode_base64(input_path: Path, decoded_path: Path) -> None:
    with input_path.open("rb") as source, decoded_path.open("wb") as output:
        remainder = b""
        finished = False
        has_data = False
        while chunk := source.read(CHUNK_SIZE):
            compact = b"".join(chunk.split())
            if not compact:
                continue
            if finished:
                raise ValueError("Invalid Base64 input")
            remainder += compact
            complete = len(remainder) // 4 * 4
            if not complete:
                continue
            encoded, remainder = remainder[:complete], remainder[complete:]
            try:
                output.write(base64.b64decode(encoded, validate=True))
            except binascii.Error as error:
                raise ValueError("Invalid Base64 input") from error
            if b"=" in encoded:
                finished = True
            has_data = True
        if remainder or not has_data:
            raise ValueError("Invalid Base64 input")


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


def decode_directory(source: Path, output: Path) -> None:
    source = Path(source)
    output = Path(output)
    if not source.is_file():
        raise ValueError(f"Not a file: {source}")
    if not output.parent.is_dir():
        raise ValueError(f"Output parent directory does not exist: {output.parent}")
    if os.path.lexists(output):
        raise FileExistsError(f"Output path already exists: {output}")
    with tempfile.TemporaryDirectory(
        prefix="directory-base64-", dir=output.parent
    ) as temporary:
        archive_path = Path(temporary) / "directory.zip"
        stage = Path(temporary) / "restored"
        _decode_base64(source, archive_path)
        with archive_path.open("rb") as decoded:
            if decoded.read(len(OLD_ENCRYPTED_MAGIC)) == OLD_ENCRYPTED_MAGIC:
                raise ValueError(
                    "This backup uses the old AES-encrypted format; "
                    "restore it with the previous script and its password"
                )
        stage.mkdir()
        _extract_archive(archive_path, stage)
        if os.path.lexists(output):
            raise FileExistsError(f"Output path already exists: {output}")
        stage.rename(output)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Encode a directory as Base64-encoded ZIP, or restore it (not encryption)"
    )
    subparsers = parser.add_subparsers(dest="action", required=True)
    for action in ("encode", "decode"):
        command = subparsers.add_parser(action)
        command.add_argument("source", type=Path)
        command.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "encode":
            encode_directory(args.source, args.output)
        else:
            decode_directory(args.source, args.output)
    except (OSError, ValueError, zipfile.BadZipFile, zipfile.LargeZipFile) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"{args.action.capitalize()}d: {args.output}")


if __name__ == "__main__":
    main()
