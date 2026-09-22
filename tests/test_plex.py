from pathlib import Path

import plex


def test_episode_filename():
    item = {
        "grandparentTitle": "The Smurfs",
        "parentIndex": 1,
        "index": 2,
        "title": 'The "Magic" / Smurf',
    }

    assert (
        plex.episode_filename(item, ".MP4")
        == "The Smurfs - S01E02 - The -Magic- - Smurf.mp4"
    )


def test_location_paths():
    value = {
        "Directory": [
            {
                "Location": [
                    {"id": 1, "path": r"C:\Seriale"},
                    {"id": 2, "path": r"D:\TV"},
                ]
            }
        ]
    }

    assert plex.location_paths(value) == [r"C:\Seriale", r"D:\TV"]


def test_infer_roots_from_paths_groups_wsl_drives():
    paths = [
        Path("/mnt/c/Seriale/Show A/Season 1/a.mkv"),
        Path("/mnt/c/Seriale/Show B/Season 1/b.mkv"),
        Path("/mnt/d/Filmy/Movie A/a.mkv"),
        Path("/mnt/d/Filmy/Movie B/b.mkv"),
    ]

    assert plex.infer_roots_from_paths(paths) == [
        Path("/mnt/c/Seriale"),
        Path("/mnt/d/Filmy"),
    ]


def test_matching_root_prefers_most_specific():
    path = Path("/mnt/c/Seriale/Smurfs/Season 1/a.mp4")
    roots = [Path("/mnt/c"), Path("/mnt/c/Seriale")]

    assert plex.matching_root(path, roots) == Path("/mnt/c/Seriale")


def test_rename_video_moves_matching_subtitle(tmp_path):
    source = tmp_path / "Old Name.mp4"
    subtitle = tmp_path / "Old Name.pl.srt"
    target = tmp_path / "New Name.mp4"

    source.write_bytes(b"video")
    subtitle.write_text("subtitle", encoding="utf-8")

    result = plex.rename_video(source, target, dry=False)

    assert result == target
    assert target.exists()
    assert not source.exists()
    assert (tmp_path / "New Name.pl.srt").read_text(encoding="utf-8") == "subtitle"
    assert not subtitle.exists()


def test_rename_video_keeps_source_on_conflict(tmp_path):
    source = tmp_path / "Old.mp4"
    target = tmp_path / "New.mp4"
    source.write_bytes(b"old")
    target.write_bytes(b"new")

    result = plex.rename_video(source, target, dry=False)

    assert result == source
    assert source.read_bytes() == b"old"
    assert target.read_bytes() == b"new"
