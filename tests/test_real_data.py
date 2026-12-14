"""Offline unit tests run first. Fetching the real files enables this integration check."""

import pytest

from fetch_data import DATA, FILES
from load_data import load_catalog
from search import InvertedIndex, full_scan


@pytest.mark.skipif(not all((DATA / name).is_file() for name in FILES), reason="Run python fetch_data.py")
def test_checkin_sample_matches_original_coverage():
    catalog = load_catalog(limit=5000)
    assert len(catalog.tracks) == 5000
    assert sum(catalog.genres.values()) == 1856
    index = InvertedIndex(catalog)
    for query in ["night train", "moonlight", "home", "i"]:
        expected = full_scan(catalog, query)
        actual = index.search(query)
        assert actual.scores == expected.scores
        assert actual.top(10) == expected.top(10)
