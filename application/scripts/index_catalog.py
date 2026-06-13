#!/usr/bin/env python3
from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from song_detective.catalog import build_catalog_index  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Index downloaded songs for Song Detective.")
    parser.add_argument("--full", action="store_true", help="Index every downloaded song instead of the MVP subset.")
    parser.add_argument("--max-tracks", type=int, default=24, help="Number of songs to index for the MVP subset.")
    parser.add_argument("--seconds", type=float, default=18, help="Seconds per track to fingerprint.")
    args = parser.parse_args()

    catalog = build_catalog_index(
        limit_seconds=args.seconds,
        max_tracks=None if args.full else args.max_tracks,
        progress=True,
    )
    print(f"Indexed {catalog['track_count']} of {catalog['training_track_total']} discovered tracks")
    print(f"Created {catalog['hash_count']} unique fingerprint hashes")
    if catalog.get("errors"):
        print("Skipped files:")
        for item in catalog["errors"]:
            print(f"- {item['filename']}: {item['error']}")


if __name__ == "__main__":
    main()
