import argparse
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

DEFAULT_PLEX_URL = os.environ.get("PLEX_URL", "http://127.0.0.1:32400")
DEFAULT_WORKERS = 4
VIDEO_EXTS = {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v", ".mpg", ".mpeg", ".ts"}
SUBTITLE_EXTS = {".srt", ".ass", ".ssa", ".sub", ".vtt"}

logger = logging.getLogger("plex")
handler = logging.StreamHandler()
handler.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
logger.addHandler(handler)


@dataclass(frozen=True)
class MediaJob:
    source: Path
    target: Path
    root: Path
    plex_path: str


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
        return json.loads(result.stdout.decode("utf-8-sig", errors="replace"))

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
        path.resolve().relative_to(root.resolve())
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


def location_paths(value: object) -> list[str]:
    paths = []

    if isinstance(value, dict):
        locations = value.get("Location", [])
        if isinstance(locations, dict):
            locations = [locations]
        for location in locations:
            if isinstance(location, dict) and location.get("path"):
                paths.append(str(location["path"]))

        for key in ("Directory",):
            children = value.get(key, [])
            if isinstance(children, dict):
                children = [children]
            for child in children:
                paths.extend(location_paths(child))

    elif isinstance(value, list):
        for child in value:
            paths.extend(location_paths(child))

    return paths


def infer_roots_from_paths(paths: list[Path]) -> list[Path]:
    groups = {}

    for path in paths:
        parent = path.parent.resolve()
        parts = parent.parts
        if len(parts) >= 3 and parts[1] == "mnt":
            key = tuple(parts[:3])
        else:
            key = (parent.anchor or "/",)
        groups.setdefault(key, []).append(parent)

    roots = []
    for group in groups.values():
        try:
            common = Path(os.path.commonpath([str(path) for path in group])).resolve()
        except ValueError:
            roots.extend(group)
            continue
        roots.append(common)

    return sorted(set(roots), key=lambda path: str(path).casefold())


def detect_library_roots(
    library: dict,
    metadata: list[dict],
    token: str,
    plex_url: str,
) -> list[Path]:
    raw_paths = location_paths(library)

    if not raw_paths and library.get("key"):
        details = plex_container(
            f"/library/sections/{library['key']}",
            token,
            plex_url,
        )
        raw_paths = location_paths(details)

    roots = []
    for raw_path in raw_paths:
        root = windows_to_local(raw_path).expanduser().resolve()
        if root not in roots:
            roots.append(root)

    if roots:
        return roots

    media_paths = []
    for item in metadata:
        for part in parts_for_item(item, token, plex_url):
            value = part.get("file")
            if value:
                media_paths.append(windows_to_local(value))

    return infer_roots_from_paths(media_paths)


def matching_root(path: Path, roots: list[Path]) -> Path | None:
    matches = [root for root in roots if is_inside_root(path, root)]
    if not matches:
        return None
    return max(matches, key=lambda root: len(root.parts))


def expected_target(item: dict, kind: str, source: Path) -> Path:
    if kind == "show":
        name = episode_filename(item, source.suffix)
    else:
        name = movie_filename(item, source.suffix)
    return source.with_name(name)


def collect_jobs(
    item: dict,
    kind: str,
    roots: list[Path],
    token: str,
    plex_url: str,
) -> list[MediaJob]:
    jobs = []

    for part in parts_for_item(item, token, plex_url):
        plex_path = part["file"]
        source = windows_to_local(plex_path)

        if source.suffix.lower() not in VIDEO_EXTS:
            continue

        root = matching_root(source, roots)
        if root is None:
            continue

        jobs.append(
            MediaJob(
                source=source,
                target=expected_target(item, kind, source),
                root=root,
                plex_path=plex_path,
            )
        )

    return jobs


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

        logger.info(
            "%sSubtitle rename: %s -> %s",
            "[DRY] " if dry else "",
            subtitle.name,
            target.name,
        )
        if not dry:
            subtitle.rename(target)


def rename_video(path: Path, target: Path, dry: bool) -> Path:
    if path == target:
        return path

    if target.exists():
        logger.warning(
            "Rename conflict; both source and target exist, keeping source: %s -> %s",
            path,
            target,
        )
        return path

    logger.info("%sRename: %s -> %s", "[DRY] " if dry else "", path.name, target.name)

    if dry:
        return target

    rename_related_subtitles(path, target, False)
    path.rename(target)
    return target


def apply_rename_phase(jobs: list[MediaJob], dry: bool, rename: bool) -> list[Path]:
    final_paths = []

    logger.info("Phase 1/2: rename (%d media files)", len(jobs))

    for job in jobs:
        source = job.source
        target = job.target

        if source.exists():
            current = rename_video(source, target, dry) if rename else source
            final_paths.append(current)
            continue

        if target.exists():
            logger.info("Already renamed: %s", target)
            final_paths.append(target)
            continue

        logger.warning("Missing file: Plex=%s WSL=%s", job.plex_path, source)

    return list(dict.fromkeys(final_paths))


def run_subliminal(path: Path, subliminal: str) -> tuple[Path, int, str, str]:
    result = subprocess.run(
        [subliminal, "download", "-l", "pl", str(path)],
        capture_output=True,
        text=True,
    )
    return path, result.returncode, result.stdout.strip(), result.stderr.strip()


def subtitle_phase(
    paths: list[Path],
    subliminal: str | None,
    dry: bool,
    workers: int,
) -> None:
    logger.info("Phase 2/2: Polish subtitles (%d media files, %d workers)", len(paths), workers)

    if dry:
        for path in paths:
            logger.info("[DRY] Polish subtitles: %s", path)
        return

    if not subliminal:
        raise RuntimeError(
            "Nie znaleziono subliminal. Zainstaluj: sudo apt install -y pipx && pipx install subliminal"
        )

    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="subtitles") as executor:
        futures = {
            executor.submit(run_subliminal, path, subliminal): path
            for path in paths
            if path.exists()
        }

        completed = 0
        total = len(futures)

        for future in as_completed(futures):
            path = futures[future]
            completed += 1
            try:
                result_path, returncode, stdout, stderr = future.result()
            except Exception as exc:
                logger.error("[%d/%d] Subtitle worker failed for %s: %s", completed, total, path, exc)
                continue

            if returncode == 0:
                logger.info("[%d/%d] Subtitles done: %s", completed, total, result_path)
                if stdout:
                    logger.debug("%s", stdout)
            else:
                logger.warning(
                    "[%d/%d] subliminal exit=%d for %s%s",
                    completed,
                    total,
                    returncode,
                    result_path,
                    f": {stderr}" if stderr else "",
                )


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
        description="Rename Plex media from Plex metadata, then download Polish subtitles"
    )
    parser.add_argument(
        "--root",
        action="append",
        help="Optional media root. Repeat for multiple roots. If omitted, roots are detected from Plex.",
    )
    parser.add_argument(
        "--plex-url",
        default=DEFAULT_PLEX_URL,
        help=f"Plex server URL (default: {DEFAULT_PLEX_URL})",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=DEFAULT_WORKERS,
        help=f"Parallel subtitle downloads (default: {DEFAULT_WORKERS})",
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
        help="Remove video files under detected/selected roots that are not referenced by Plex.",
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

    if args.workers < 1:
        raise RuntimeError("--workers musi byc >= 1")

    if is_wsl() and not shutil.which("curl.exe"):
        raise RuntimeError(
            "Nie znaleziono curl.exe. W WSL jest wymagany do polaczenia z Plexem dzialajacym na Windows."
        )

    dry = not args.force
    rename = not args.no_rename
    subtitles = not args.no_subtitles
    explicit_roots = [normalize_root(value) for value in args.root] if args.root else None

    if explicit_roots:
        missing_roots = [root for root in explicit_roots if not root.exists()]
        if missing_roots:
            raise RuntimeError(f"Root does not exist: {missing_roots[0]}")

    subliminal = find_subliminal()
    if not dry and subtitles and not subliminal:
        raise RuntimeError(
            "Nie znaleziono subliminal. Zainstaluj: sudo apt install -y pipx && pipx install subliminal"
        )

    token = get_plex_token()

    logger.info("Plex token loaded: %d chars", len(token))
    logger.info("Plex: %s", args.plex_url)
    logger.info("Mode: %s", "DRY RUN" if dry else "APPLY")
    logger.info("Roots: %s", ", ".join(map(str, explicit_roots)) if explicit_roots else "auto-detect from Plex")

    sections = plex_container("/library/sections", token, args.plex_url).get("Directory", [])
    jobs_by_source = {}
    valid_by_root = {}
    detected_roots = set()
    matched_libraries = 0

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
        roots = explicit_roots or detect_library_roots(library, metadata, token, args.plex_url)

        if not roots:
            logger.warning("Could not detect roots for Plex library: %s", library_name)
            continue

        for root in roots:
            detected_roots.add(root)
            valid_by_root.setdefault(root, set())

        library_jobs = 0

        for item in metadata:
            for job in collect_jobs(
                item=item,
                kind=library_type,
                roots=roots,
                token=token,
                plex_url=args.plex_url,
            ):
                key = str(job.source).casefold()
                jobs_by_source[key] = job
                valid_by_root[job.root].add(job.source.resolve())
                valid_by_root[job.root].add(job.target.resolve())
                library_jobs += 1

        if library_jobs:
            matched_libraries += 1
            logger.info(
                "Matched Plex library: %s (%s), roots=%s, media=%d",
                library_name,
                library_type,
                ", ".join(map(str, roots)),
                library_jobs,
            )

    jobs = list(jobs_by_source.values())

    if not jobs:
        logger.info("Done. No matching media files found.")
        return

    final_paths = apply_rename_phase(jobs, dry=dry, rename=rename)

    if subtitles:
        subtitle_phase(
            final_paths,
            subliminal=subliminal,
            dry=dry,
            workers=args.workers,
        )

    if args.clean:
        for root in sorted(detected_roots, key=lambda path: str(path).casefold()):
            if root.exists():
                clean_library(root, valid_by_root.get(root, set()), dry)

    logger.info(
        "Done. Matched libraries=%d, media files=%d, roots=%d, mode=%s",
        matched_libraries,
        len(jobs),
        len(detected_roots),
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
