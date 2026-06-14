from pathlib import Path

from song_detective.metadata import parse_track_metadata


def test_parse_artist_title_filename():
    metadata = parse_track_metadata(Path("Adele - Rolling in the Deep.mp3"))

    assert metadata["artist"] == "Adele"
    assert metadata["title"] == "Rolling in the Deep"
    assert metadata["display_title"] == "Adele - Rolling in the Deep"


def test_parse_title_only_filename():
    metadata = parse_track_metadata(Path("Mystery Clip.mp3"))

    assert metadata["artist"] == ""
    assert metadata["title"] == "Mystery Clip"
    assert metadata["display_title"] == "Mystery Clip"
