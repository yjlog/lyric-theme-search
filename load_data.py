"""Validate sparse musiXmatch rows and left-join two MSD metadata files."""

import argparse
from pathlib import Path
from collections.abc import Iterator

from catalog import Catalog, Track
from fetch_data import DATA


def lyric_rows(path: Path, limit: int | None = None) -> Iterator[tuple[str, dict]]:
    """Decode 1-based term IDs, rejecting missing headers and invalid counts."""
    if limit is not None and limit < 1:
        raise ValueError("limit must be positive")
    vocabulary = []
    seen = set()
    with path.open(encoding="utf-8") as source:
        for number, raw in enumerate(source, 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("%"):
                if vocabulary:
                    raise ValueError(f"Repeated vocabulary at line {number}")
                vocabulary = line[1:].split(",")
                if "" in vocabulary or len(set(vocabulary)) != len(vocabulary):
                    raise ValueError("Invalid vocabulary")
                continue
            track_id, _, *entries = line.split(",")
            if not vocabulary or not track_id or track_id in seen or not entries:
                raise ValueError(f"Invalid or duplicate track at line {number}")
            seen.add(track_id)
            counts = {}
            for entry in entries:
                index, count = map(int, entry.split(":"))
                if not 1 <= index <= len(vocabulary) or count < 1:
                    raise ValueError(f"Invalid word count at line {number}")
                term = vocabulary[index - 1]
                if term in counts:
                    raise ValueError(f"Repeated word at line {number}")
                counts[term] = count
            yield track_id, counts
            if len(seen) == limit:
                return
    if not seen:
        raise ValueError("No lyric tracks found")


def load_genres(path: Path) -> dict[str, str]:
    """Keep the majority annotation. Missing labels are left out of the map."""
    labels = {}
    with path.open(encoding="utf-8") as source:
        for line in source:
            if line.startswith("#") or not line.strip():
                continue
            track_id, genre, *_ = line.rstrip("\r\n").split("\t")
            if not track_id or track_id in labels:
                raise ValueError("Missing or duplicate genre ID")
            if genre.strip():
                labels[track_id] = genre.strip()
    return labels


def load_catalog(folder: Path = DATA, limit: int | None = None) -> Catalog:
    """Retain lyric records in file order, even when no genre or title is available."""
    rows = dict(lyric_rows(folder / "mxm_dataset_train.txt", limit))
    genres = load_genres(folder / "msd_tagtraum_cd2c.cls")
    names = {}
    with (folder / "unique_tracks.txt").open(encoding="utf-8") as source:
        for raw in source:
            track_id, _, artist, title = raw.rstrip("\r\n").split("<SEP>", 3)
            if track_id in rows:
                if track_id in names:
                    raise ValueError(f"Duplicate metadata ID {track_id}")
                names[track_id] = (title.strip() or track_id, artist.strip() or "Unknown artist")

    def recordings():
        for track_id, counts in rows.items():
            title, artist = names.get(track_id, (track_id, "Unknown artist"))
            yield Track(track_id, title, artist, genres.get(track_id), counts)

    return Catalog(recordings())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lyrics", type=Path)
    parser.add_argument("genres", type=Path)
    parser.add_argument("--limit", type=int, default=5000)
    args = parser.parse_args()
    tracks = dict(lyric_rows(args.lyrics, args.limit))
    labels = load_genres(args.genres)
    with args.lyrics.open(encoding="utf-8") as source:
        size = next(line.count(",") + 1 for line in source if line.startswith("%"))
    print(f"Loaded {len(tracks):,} lyric tracks and {size:,} vocabulary terms.")
    print(f"Genre matched {len(tracks.keys() & labels.keys()):,}/{len(tracks):,} tracks by MSD Track ID.")
