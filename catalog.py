"""The track model and the corpus-wide statistics shared by both retrieval methods."""

from collections import Counter
from collections.abc import Mapping, Iterable
from dataclasses import dataclass
from math import log
from types import MappingProxyType


@dataclass(frozen=True, slots=True)
class Track:
    """One recording with a nonblank ID and a nonempty map of positive counts.

    Keys are distinct lowercase vocabulary terms. A missing genre is None.
    An immutable snapshot prevents an edit from invalidating the search index.
    """

    track_id: str
    title: str
    artist: str
    genre: str | None
    counts: Mapping[str, int]

    def __post_init__(self):
        if not self.track_id.strip() or not self.counts:
            raise ValueError("A track needs an ID and at least one count")
        if self.genre is not None and not self.genre.strip():
            raise ValueError("Use None for missing genres")
        for term, count in self.counts.items():
            if not term or term != term.lower() or type(count) is not int or count <= 0:
                raise ValueError("Expected lowercase terms and positive integer counts")
        object.__setattr__(self, "counts", MappingProxyType(dict(self.counts)))

    def strongest_terms(self, idf: Mapping[str, float], limit: int = 8):
        """Return this recording's most heavily weighted terms, breaking ties by term."""
        weights = [(term, weight(count, idf[term])) for term, count in self.counts.items()]
        return sorted(weights, key=lambda item: (-item[1], item[0]))[:limit]


def weight(count: int, idf: float) -> float:
    """Give repeated occurrences diminishing weight."""
    return (1 + log(count)) * idf


class Catalog:
    """Nonempty tuple of tracks with unique IDs. IDF always uses the entire corpus."""

    def __init__(self, tracks: Iterable[Track]):
        self.tracks = tuple(tracks)
        if not self.tracks:
            raise ValueError("No tracks")
        self.by_id = {track.track_id: track for track in self.tracks}
        if len(self.by_id) != len(self.tracks):
            raise ValueError("Duplicate track ID")
        self.genres = Counter(track.genre for track in self.tracks if track.genre)
        frequency = Counter()
        for track in self.tracks:
            frequency.update(track.counts.keys())
        self.idf = {
            term: 1 + log((1 + len(self.tracks)) / (1 + count))
            for term, count in frequency.items()
        }
