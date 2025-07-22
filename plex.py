import argparse, logging, re, requests
from pathlib import Path

# Configuration\ nPLEX_URL = "http://localhost:32400"
TOKEN = "5ns86_LpYwjzkZSDz69P"
HEADERS = {"X-Plex-Token": TOKEN, "Accept": "application/json"}
VIDEO_EXTS = {'.mp4', '.mkv', '.avi', '.mov', '.wmv', '.flv', '.webm', '.m4v', '.mpg', '.mpeg', '.ts'}

# Logging setup
logger = logging.getLogger("plex")
handler = logging.StreamHandler()
handler.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
logger.addHandler(handler)

# Helpers
def api(path: str):
    r = requests.get(PLEX_URL + path, headers=HEADERS)
    r.raise_for_status()
    return r.json().get("MediaContainer", {}).get("Metadata", [])

def sanitize(name: str) -> str:
    return re.sub(r'[\\/*?:"<>|]', "_", name)

def get_parts(item: dict) -> list[Path]:
    meta = api(item['key'])[0]
    return [Path(p['file']) for p in meta['Media'][0]['Part']]

# Core functionality
def rename_series(dry: bool, root: str):
    root = Path(root)
    for show in api("/library/sections/1/all"):  # TV shows
        title = sanitize(show.get('title', 'Unknown'))
        for season in api(show['key']):
            for ep in api(season['key']):
                stem = f"S{int(ep['parentIndex']):02d}E{int(ep['index']):02d} {sanitize(ep.get('title', ''))}"
                out_dir = root / title
                out_dir.mkdir(parents=True, exist_ok=True)
                for old in get_parts(ep):
                    new = out_dir / (stem + old.suffix)
                    if old.resolve() != new.resolve():
                        logger.info(f"{'[DRY]' if dry else ''} Rename: {old} -> {new}")
                        if not dry:
                            old.rename(new)

def clean_library(dry: bool, root: str):
    root = Path(root)
    # Gather valid files from Plex
    valid = set(p.resolve() for sec in ("/library/sections/1/all", "/library/sections/2/all") for i in api(sec) for p in get_parts(i))
    # Remove extraneous files
    for f in root.rglob("*"):
        if f.is_file() and f.suffix.lower() in VIDEO_EXTS and f.resolve() not in valid:
            logger.info(f"{'[DRY]' if dry else ''} Remove: {f}")
            if not dry: f.unlink()
    # Remove empty dirs\ n    for d in sorted([p.parent for p in valid], key=lambda p: len(p.parts), reverse=True):
        if not any(d.rglob(f'*{ext}') for ext in VIDEO_EXTS):
            logger.info(f"{'[DRY]' if dry else ''} Rm dir: {d}")
            if not dry: d.rmdir()

# CLI
def main():
    p = argparse.ArgumentParser(description="Plex file organizer")
    p.add_argument("--root", default="C:\\Seriale", help="Root folder")
    p.add_argument("--force", action="store_false", dest="dry", help="Apply changes")
    p.add_argument("--clean", action="store_true", help="Clean library")
    p.add_argument("--debug", action="store_true")
    p.add_argument("--quiet", action="store_true")
    args = p.parse_args()

    if args.debug:
        logger.setLevel(logging.DEBUG)
    elif args.quiet:
        logger.setLevel(logging.WARNING)
    else:
        logger.setLevel(logging.INFO)

    rename_series(args.dry, args.root)
    if args.clean:
        clean_library(args.dry, args.root)

if __name__ == "__main__":
    main()
