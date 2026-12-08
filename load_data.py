"""Read the musiXmatch bag-of-words sample and check Tagtraum genre coverage."""

import argparse
from pathlib import Path


def load_lyrics(path: Path, limit: int) -> tuple[list[str], dict[str, dict[int, int]]]:
    """Return vocabulary and sparse positive word counts by unique MSD track ID."""
    vocabulary = []
    tracks = {}
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("%"):
                vocabulary = line[1:].split(",")
                continue

            track_id, _, *entries = line.split(",")
            if not vocabulary or track_id in tracks:
                raise ValueError(f"Missing vocabulary or duplicate track ID on line {line_number}")
            counts = {}
            for entry in entries:
                index, count = map(int, entry.split(":"))
                if not 1 <= index <= len(vocabulary) or count < 1 or index in counts:
                    raise ValueError(f"Invalid word count on line {line_number}")
                counts[index] = count
            tracks[track_id] = counts
            if len(tracks) >= limit:
                break

    if not tracks:
        raise ValueError("No lyric tracks found")
    return vocabulary, tracks


def load_genres(path: Path) -> dict[str, str]:
    """Return the majority genre label for each annotated MSD track."""
    genres = {}
    with path.open(encoding="utf-8") as source:
        for line in source:
            line = line.strip()
            if line and not line.startswith("#"):
                track_id, genre, *_ = line.split("\t")
                genres[track_id] = genre
    return genres


def main() -> None:
    """Print the number of tracks, vocabulary terms, and linked genre labels."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lyrics", type=Path)
    parser.add_argument("genres", type=Path)
    parser.add_argument("--limit", type=int, default=5000)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")

    vocabulary, tracks = load_lyrics(args.lyrics, args.limit)
    genres = load_genres(args.genres)
    matches = len(tracks.keys() & genres.keys())
    print(f"Loaded {len(tracks):,} lyric tracks and {len(vocabulary):,} vocabulary terms.")
    print(f"Genre matched {matches:,}/{len(tracks):,} tracks by MSD Track ID.")


if __name__ == "__main__":
    main()
