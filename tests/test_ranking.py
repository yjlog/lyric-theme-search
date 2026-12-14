"""Discriminating examples and an independent ranking oracle for small catalogs."""

import math
import random

import pytest

from catalog import Catalog, Track
from search import InvertedIndex, full_scan


def song(key, counts, genre=None):
    return Track(key, key, "Artist", genre, counts)


@pytest.fixture
def tiny():
    return Catalog([
        song("C", {"train": 4}, "Rock"),
        song("B", {"night": 2, "train": 2}, "Country"),
        song("A", {"night": 4}, "Rock"),
        song("D", {"home": 8}),
    ])


def test_two_term_ranking(tiny):
    """Overwriting contributions loses B's lead. Insertion-order ties put C before A."""
    hits = InvertedIndex(tiny).search("night train").top(3)
    reference = full_scan(tiny, "night train").top(3)
    assert [h.track.track_id for h in hits] == ["B", "A", "C"]
    assert hits == reference
    idf = 1 + math.log(5 / 3)
    assert hits[0].score == pytest.approx(2 * (1 + math.log(2)) * idf)
    assert hits[1].score == pytest.approx((1 + math.log(4)) * idf)


def test_rare_term_uses_smoothed_document_frequency(tiny):
    hits = InvertedIndex(tiny).search("night home").top()
    assert hits[0].track.track_id == "D"
    assert hits[0].score == pytest.approx((1 + math.log(8)) * (1 + math.log(5 / 2)))


def test_query_deduplication_explanations_and_limit(tiny):
    index = InvertedIndex(tiny)
    result = index.search(" Train, NIGHT night! missing ")
    assert result.top() == index.search("night train").top()
    assert result.top(1) == result.top()[:1]
    assert {word for word, _ in result.top()[0].components} == {"night", "train"}
    for hit in result.top():
        assert sum(value for _, value in hit.components) == hit.score
    with pytest.raises(ValueError):
        result.top(0)


@pytest.mark.parametrize("query", ["", "   ", "???", "never_in_catalog"])
def test_no_matches(tiny, query):
    assert InvertedIndex(tiny).search(query).top() == []


def test_filtered_top_k_uses_global_idf_and_filters_before_cutoff(tiny):
    result = InvertedIndex(tiny).search("night train")
    assert result.top(1, "Rock") == [result.top()[1]]
    assert result.top(1, "Blues") == []


def test_genres_count_unique_matches_and_include_zero(tiny):
    index = InvertedIndex(tiny)
    rates = index.search("night home").by_genre()
    assert [(r.genre, r.matches, r.total) for r in rates] == [
        ("Country", 1, 1), ("Rock", 1, 2)
    ]
    assert all(row.rate == 0 for row in index.search("home").by_genre())
    assert index.search("night train").by_genre()[0].matches == 1
    assert len(index.search("home").top()) == 1


def test_index_skips_unrelated_rows(tiny):
    index = InvertedIndex(tiny)
    assert list(index.postings["home"]) == [3]
    assert sum(map(len, index.postings.values())) == 5


def test_against_independent_oracle():
    """Recompute document frequencies, weights and global order without the search code."""
    rng = random.Random(507)
    words = ["night", "train", "home", "blue", "sky"]
    tracks = [song(str(i), {word: rng.randint(1, 6)
                           for word in rng.sample(words, rng.randint(1, 4))})
              for i in range(60)]
    catalog = Catalog(tracks)
    index = InvertedIndex(catalog)
    for _ in range(40):
        query = rng.choices(words + ["unknown"], k=4)
        expected = []
        for track in tracks:
            score = 0.0
            for term in sorted(set(query)):
                if term in track.counts:
                    df = sum(term in other.counts for other in tracks)
                    score += (1 + math.log(track.counts[term])) * (1 + math.log(61 / (1 + df)))
            if score:
                expected.append((track.track_id, score))
        expected.sort(key=lambda row: (-row[1], row[0]))
        text = " ".join(query)
        for result in (index.search(text), full_scan(catalog, text)):
            hits = result.top(100)
            assert [hit.track.track_id for hit in hits] == [row[0] for row in expected]
            assert [hit.score for hit in hits] == pytest.approx([row[1] for row in expected])
