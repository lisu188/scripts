import argparse
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

DEFAULT_PLEX_URL = os.environ.get("PLEX_URL", "http://127.0.0.1:32400")
VIDEO_EXTS = {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v", ".mpg", ".mpeg", ".ts"}
SUBTITLE_EXTS = {".srt", ".ass", ".ssa", ".sub", ".vtt"}

logger = logging.getLogger("plex")
handler = logging.StreamHandler()
handler.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
logger.addHandler(handler)


def is_wsl() -> bool:
    if os.environ.get("WSL_DISTRO_NAME"):
        return True
    try:
        return "microsoft" in Path("/proc/sys/kernel/osrelease").read_text().lower()
    except OSError:
        return False


def get_plex_token() -> str:
    token = os.environ.get("PLEX_TOKEN", "").strip()
    if token:
        return token

    reg = shutil.which("reg.exe")
    if reg:
        result = subprocess.run(
            [
                reg,
                "query",
                r"HKCU\Software\Plex, Inc.\Plex Media Server",
                "/v",
                "PlexOnlineToken",
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            match = re.search(r"PlexOnlineToken\s+REG_SZ\s+(\S+)", result.stdout)
            if match:
                return match.group(1).strip()

    raise RuntimeError(
        "Nie znaleziono tokenu Plex. Ustaw PLEX_TOKEN albo uruchom skrypt w WSL/Windows z dostepem do rejestru Windows."
    )


def plex_get(path: str, token: str, plex_url: str) -> dict:
    url = f"{plex_url.rstrip('/')}{path}"

    if is_wsl() and shutil.which("curl.exe"):
        result = subprocess.run(
            [
                "curl.exe",
                "-fsS",
                "-H",
                f"X-Plex-Token: {token}",
                "-H",
                "Accept: application/json",
                url,
            ],
            capture_output=True,
        )
        if result.returncode != 0:
            error = result.stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"Plex API error dla {path}: {error}")
        raw = result.stdout.decode("utf-8-sig", errors="replace")
        return json.loads(raw)

    request = urllib.request.Request(
        url,
        headers={
            "X-Plex-Token": token,
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def plex_container(path: str, token: str, plex_url: str) -> dict:
    return plex_get(path, token, plex_url).get("MediaContainer", {})


def windows_to_local(value: str) -> Path:
    if is_wsl():
        match = re.match(r"^([A-Za-z]):[\\/](.*)$", value)
        if match:
            drive = match.group(1).lower()
            rest = match.group(2).replace("\\", "/")
            return Path(f"/mnt/{drive}/{rest}")
    return Path(value)


def normalize_root(value: str) -> Path:
    return windows_to_local(value).expanduser().resolve()


def is_inside_root(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root)
        return True
    except ValueError:
        return False


def sanitize(name: str) -> str:
    name = re.sub(r'[\\/*?:"<>|]', "-", name)
    name = re.sub(r"\s+", " ", name)
    return name.strip(" .")


def episode_filename(item: dict, extension: str) -> str:
    show = sanitize(item.get("grandparentTitle") or "Unknown")
    season = int(item.get("parentIndex", 0))
    episode = int(item.get("index", 0))
    title = sanitize(item.get("title") or "")
    return f"{show} - S{season:02d}E{episode:02d} - {title}{extension.lower()}"


def movie_filename(item: dict, extension: str) -> str:
    title = sanitize(item.get("title") or "Unknown")
    year = item.get("year")
    return f"{title} ({year}){extension.lower()}" if year else f"{title}{extension.lower()}"


def parts_for_item(item: dict, token: str, plex_url: str) -> list[dict]:
    parts = [
        part
        for media in item.get("Media", [])
        for part in media.get("Part", [])
        if part.get("file")
    ]
    if parts:
        return parts

    key = item.get("key")
    if not key:
        return []

    metadata = plex_container(key, token, plex_url).get("Metadata", [])
    if not metadata:
        return []

    return [
        part
        for media in metadata[0].get("Media", [])
        for part in media.get("Part", [])
        if part.get("file")
    ]


def find_subliminal() -> str | None:
    executable = shutil.which("subliminal")
    if executable:
        return executable

    candidate = Path.home() / ".local" / "bin" / "subliminal"
    if candidate.is_file() and os.access(candidate, os.X_OK):
        return str(candidate)

    return None


def rename_related_subtitles(old_video: Path, new_video: Path, dry: bool) -> None:
    old_stem = old_video.stem
    new_stem = new_video.stem

    if not old_video.parent.exists():
        return

    for subtitle in old_video.parent.iterdir():
        if not subtitle.is_file():
            continue
        if subtitle.suffix.lower() not in SUBTITLE_EXTS:
            continue
        if not subtitle.name.startswith(old_stem + "."):
            continue

        suffix = subtitle.name[len(old_stem):]
        target = subtitle.with_name(new_stem + suffix)

        if target == subtitle:
            continue
        if target.exists():
            logger.warning("Subtitle target exists, skipping: %s", target)
            continue

        logger.info("%sSubtitle rename: %s -> %s", "[DRY] " if dry else "", subtitle.name, target.name)
        if not dry:
            subtitle.rename(target)


def rename_video(path: Path, target: Path, dry: bool) -> Path:
    if path == target:
        return path

    if target.exists():
        logger.warning("Rename target already exists, using it: %s", target)
        return target

    logger.info("%sRename: %s -> %s", "[DRY] " if dry else "", path.name, target.name)

    if not dry:
        rename_related_subtitles(path, target, False)
        path.rename(target)
        return target

    return target


def download_subtitles(path: Path, subliminal: str | None, dry: bool) -> None:
    if dry:
        logger.info("[DRY] Polish subtitles: %s", path)
        return

    if not subliminal:
        raise RuntimeError(
            "Nie znaleziono subliminal. Zainstaluj: sudo apt install -y pipx && pipx install subliminal"
        )

    logger.info("Polish subtitles: %s", path)
    result = subprocess.run(
        [subliminal, "download", "-l", "pl", str(path)],
        text=True,
    )
    if result.returncode != 0:
        logger.warning("subliminal returned exit code %s for %s", result.returncode, path)


def expected_target(item: dict, kind: str, source: Path) -> Path:
    if kind == "show":
        name = episode_filename(item, source.suffix)
    else:
        name = movie_filename(item, source.suffix)
    return source.with_name(name)


def process_item(
    item: dict,
    kind: str,
    root: Path,
    token: str,
    plex_url: str,
    dry: bool,
    rename: bool,
    subtitles: bool,
    subliminal: str | None,
) -> set[Path]:
    valid = set()

    for part in parts_for_item(item, token, plex_url):
        plex_path = part["file"]
        source = windows_to_local(plex_path)

        if source.suffix.lower() not in VIDEO_EXTS:
            continue
        if not is_inside_root(source, root):
            continue

        target = expected_target(item, kind, source)
        valid.add(source.resolve())
        valid.add(target.resolve())

        current = source

        if not current.exists() and target.exists():
            current = target
            logger.info("Already renamed: %s", current)
        elif not current.exists():
            logger.warning("Missing file: Plex=%s WSL=%s", plex_path, source)
            continue

        if rename and current != target:
            current = rename_video(current, target, dry)
        elif current.exists():
            current = current

        if subtitles:
            download_subtitles(current, subliminal, dry)

    return valid


def clean_library(root: Path, valid: set[Path], dry: bool) -> None:
    for file in root.rglob("*"):
        if not file.is_file():
            continue
        if file.suffix.lower() not in VIDEO_EXTS:
            continue
        if file.resolve() in valid:
            continue

        logger.info("%sRemove untracked video: %s", "[DRY] " if dry else "", file)
        if not dry:
            file.unlink()

    directories = sorted(
        [path for path in root.rglob("*") if path.is_dir()],
        key=lambda path: len(path.parts),
        reverse=True,
    )
    for directory in directories:
        try:
            next(directory.iterdir())
        except StopIteration:
            logger.info("%sRemove empty directory: %s", "[DRY] " if dry else "", directory)
            if not dry:
                directory.rmdir()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Rename Plex media from Plex metadata and download Polish subtitles"
    )
    parser.add_argument(
        "--root",
        default=str(Path.cwd()),
        help="Media root. In WSL defaults to the current directory.",
    )
    parser.add_argument(
        "--plex-url",
        default=DEFAULT_PLEX_URL,
        help=f"Plex server URL (default: {DEFAULT_PLEX_URL})",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Apply changes. Without this option the script is a dry run.",
    )
    parser.add_argument(
        "--no-rename",
        action="store_true",
        help="Do not rename media files.",
    )
    parser.add_argument(
        "--no-subtitles",
        action="store_true",
        help="Do not download Polish subtitles.",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Remove video files under root that are not referenced by Plex.",
    )
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    if args.debug:
        logger.setLevel(logging.DEBUG)
    elif args.quiet:
        logger.setLevel(logging.WARNING)
    else:
        logger.setLevel(logging.INFO)

    root = normalize_root(args.root)
    dry = not args.force
    rename = not args.no_rename
    subtitles = not args.no_subtitles

    if not root.exists():
        raise RuntimeError(f"Root does not exist: {root}")

    if is_wsl() and not shutil.which("curl.exe"):
        raise RuntimeError("Nie znaleziono curl.exe. W WSL jest wymagany do polaczenia z Plexem dzialajacym na Windows.")

    subliminal = find_subliminal()
    if not dry and subtitles and not subliminal:
        raise RuntimeError(
            "Nie znaleziono subliminal. Zainstaluj: sudo apt install -y pipx && pipx install subliminal"
        )

    token = get_plex_token()

    logger.info("Plex token loaded: %d chars", len(token))
    logger.info("Plex: %s", args.plex_url)
    logger.info("Root: %s", root)
    logger.info("Mode: %s", "DRY RUN" if dry else "APPLY")

    sections = plex_container("/library/sections", token, args.plex_url).get("Directory", [])
    valid = set()
    matched_libraries = 0
    processed_items = 0

    for library in sections:
        library_id = library.get("key")
        library_type = library.get("type")
        library_name = library.get("title") or library_id

        if library_type == "show":
            endpoint = f"/library/sections/{library_id}/allLeaves"
        elif library_type == "movie":
            endpoint = f"/library/sections/{library_id}/all"
        else:
            continue

        metadata = plex_container(endpoint, token, args.plex_url).get("Metadata", [])
        library_matched = False

        for item in metadata:
            item_valid = process_item(
                item=item,
                kind=library_type,
                root=root,
                token=token,
                plex_url=args.plex_url,
                dry=dry,
                rename=rename,
                subtitles=subtitles,
                subliminal=subliminal,
            )
            if item_valid:
                library_matched = True
                processed_items += 1
                valid.update(item_valid)

        if library_matched:
            matched_libraries += 1
            logger.info("Matched Plex library: %s (%s)", library_name, library_type)

    if args.clean:
        clean_library(root, valid, dry)

    logger.info(
        "Done. Matched libraries=%d, media items=%d, mode=%s",
        matched_libraries,
        processed_items,
        "dry-run" if dry else "applied",
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
        sys.exit(130)
    except Exception as exc:
        logger.error("%s", exc)
        sys.exit(1)
