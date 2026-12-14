"""Rank lyric matches by TF-IDF and compute within-genre match rates."""

from array import array
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from heapq import nsmallest

from catalog import Catalog, Track, weight


def terms_for(query: str) -> tuple[str, ...]:
    """Normalize a whitespace-separated query and score each distinct term once."""
    words = (part.lower().strip(".,!?;:\"()") for part in query.split())
    return tuple(sorted({word for word in words if word}))


@dataclass(frozen=True)
class Hit:
    """One matching recording. Components are positive and sum to the score."""

    track: Track
    score: float
    components: tuple[tuple[str, float], ...]


@dataclass(frozen=True)
class GenreRate:
    """A count and its nonzero denominator in one labeled genre."""

    genre: str
    matches: int
    total: int

    @property
    def rate(self) -> float:
        return self.matches / self.total


class Results:
    """All positive matches for one query. Keys are positions in the same catalog."""

    def __init__(self, catalog: Catalog, terms: tuple[str, ...], scores: Mapping[int, float]):
        self.catalog = catalog
        self.terms = terms
        self.scores = scores

    def top(self, k: int = 10, genre: str | None = None) -> list[Hit]:
        """Filter first. Higher scores win, then lexicographically smaller MSD IDs."""
        if k < 1:
            raise ValueError("k must be positive")
        tracks = self.catalog.tracks
        eligible = (i for i in self.scores if genre is None or tracks[i].genre == genre)
        winners = nsmallest(k, eligible, key=lambda i: (-self.scores[i], tracks[i].track_id))
        hits = []
        for i in winners:
            track = tracks[i]
            parts = tuple(
                (term, weight(track.counts[term], self.catalog.idf[term]))
                for term in self.terms if term in track.counts
            )
            hits.append(Hit(track, self.scores[i], parts))
        return hits

    def by_genre(self) -> list[GenreRate]:
        """Count each matching track once, including genres with zero matches."""
        counts = Counter(self.catalog.tracks[i].genre for i in self.scores)
        rates = [GenreRate(name, counts[name], total) for name, total in self.catalog.genres.items()]
        return sorted(rates, key=lambda row: (-row.rate, row.genre))


class InvertedIndex:
    """Each posting list stores every track containing its term exactly once.

    Positions refer to the catalog's stable ordering. Counts live on the track.
    """

    def __init__(self, catalog: Catalog):
        self.catalog = catalog
        self.postings = {term: array("I") for term in catalog.idf}
        for i, track in enumerate(catalog.tracks):
            for term in track.counts:
                self.postings[term].append(i)

    def search(self, query: str) -> Results:
        """Visit only matching postings and accumulate all distinct term contributions."""
        terms = terms_for(query)
        scores = {}
        for term in terms:
            for i in self.postings.get(term, ()):
                count = self.catalog.tracks[i].counts[term]
                scores[i] = scores.get(i, 0.0) + weight(count, self.catalog.idf[term])
        return Results(self.catalog, terms, scores)


def full_scan(catalog: Catalog, query: str) -> Results:
    """Reference algorithm. Evaluate every recording without reading any posting list."""
    terms = terms_for(query)
    scores = {}
    for i, track in enumerate(catalog.tracks):
        score = 0.0
        for term in terms:
            count = track.counts.get(term)
            if count:
                score += weight(count, catalog.idf[term])
        if score:
            scores[i] = score
    return Results(catalog, terms, scores)
