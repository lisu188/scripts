import os
import re
import json
import requests
import argparse

PLEX_URL = 'http://localhost:32400'
HEADERS = {
    "X-Plex-Token": "5ns86_LpYwjzkZSDz69P",
    "Accept": "application/json"
}


def are_paths_equal(path1: str, path2: str) -> bool:
    """
    Checks if two file paths refer to the same file after normalization and resolution.

    Args:
        path1 (str): The first file path.
        path2 (str): The second file path.

    Returns:
        bool: True if the paths refer to the same file, False otherwise.
    """
    try:
        # Normalize and resolve both paths
        resolved_path1 = os.path.abspath(os.path.normpath(path1))
        resolved_path2 = os.path.abspath(os.path.normpath(path2))
        return resolved_path1 == resolved_path2
    except Exception as e:
        print(f"Error resolving paths: {e}")
        return False


def sanitize_filename(name: str) -> str:
    """
    Removes or replaces characters generally not allowed in filenames on most OSes.
    """
    # Replace invalid chars (\/:*?"<>|) with underscores
    return re.sub(r'[\\/*?:"<>|]', '_', name)


def get_url(postfix: str) -> dict:
    """
    Fetch JSON data from a Plex endpoint.
    """
    response = requests.get(PLEX_URL + postfix, headers=HEADERS)
    response.raise_for_status()
    return response.json()


def get_movies() -> dict:
    """
    Fetch all movies from Plex library section 1 (adjust if needed).
    """
    return get_url('/library/sections/1/all')


def get_series() -> dict:
    """
    Fetch all series (TV shows) from Plex library section 1 (adjust if needed).
    """
    return get_url('/library/sections/1/all')


def get_files_for_item(item_data: dict) -> list:
    """
    Returns a list of physical file paths for the Media/Parts of a Plex item (movie or episode).
    """
    metadata = get_url(item_data['key'])['MediaContainer']['Metadata'][0]
    parts = metadata['Media'][0]['Part']
    return [part['file'] for part in parts]


def rename_series_files(series_data: dict, dry_run: bool = True):
    """
    Renames each episode as:
        <BaseFolder>/<SeriesName>/S01E02_EpisodeTitle.ext
    """
    for show in series_data['MediaContainer']['Metadata']:
        # "show" is the entire TV series entry, so we need to fetch episodes
        # by calling its 'key': e.g., "/library/metadata/<id>/children"
        show_children = get_url(show['key'])

        # For each season or direct episodes listing:
        for season in show_children['MediaContainer'].get('Metadata', []):
            season_children_url = season['key']
            season_data = get_url(season_children_url)

            for episode in season_data['MediaContainer'].get('Metadata', []):
                show_name = episode.get('grandparentTitle', 'UnknownShow')
                season_number = episode.get('parentIndex', 0)  # e.g., 1
                episode_number = episode.get('index', 0)  # e.g., 2
                episode_title = episode.get('title', '')

                # Build "S01E02 EpisodeTitle"
                new_file_stem = "S{:02d}E{:02d} {}".format(
                    season_number,
                    episode_number,
                    sanitize_filename(episode_title)
                )

                file_paths = get_files_for_item(episode)
                for old_path in file_paths:
                    directory, old_filename = os.path.split(old_path)
                    _, extension = os.path.splitext(old_filename)

                    # Subfolder is the series name
                    series_folder = os.path.join(directory, '..', sanitize_filename(show_name))
                    # Create the series folder if needed
                    if not dry_run:
                        os.makedirs(series_folder, exist_ok=True)

                    new_filename = new_file_stem + extension
                    new_path = os.path.join(series_folder, new_filename)

                    if not are_paths_equal(old_path, new_path):
                        if dry_run:
                            print(f"[DRY RUN] Episode rename:\n  {old_path}\n  -> {new_path}\n")
                        else:
                            print(f"Renaming episode:\n  {old_path}\n  -> {new_path}\n")
                            os.rename(old_path, new_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Rename Plex movie and TV show files to match Plex metadata."
    )
    # By default, dry_run=True
    parser.add_argument(
        "--force",
        action="store_false",
        dest="dry_run",
        help="Disable dry-run and actually rename files on disk."
    )

    args = parser.parse_args()
    dry_run = args.dry_run  # True by default

    # 1. Rename Movies
    # print("Fetching movie data...")
    # movie_data = get_movies()
    # rename_movie_files(movie_data, dry_run=dry_run)

    # 2. Rename Series
    print("Fetching series data...")
    series_data = get_series()
    rename_series_files(series_data, dry_run=dry_run)
