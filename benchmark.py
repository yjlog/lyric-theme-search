"""Reproduce the scaling experiment on nested prefixes of the same real catalog."""

import platform
import sys
from statistics import median
from time import perf_counter

from catalog import Catalog
from load_data import load_catalog
from search import full_scan, InvertedIndex, terms_for

QUERIES = ("moonlight", "night train", "love", "i")
REPEATS = 7


def measure(catalog: Catalog):
    """Use identical top-10 work, excluding the one-time build from both queries."""
    start = perf_counter()
    index = InvertedIndex(catalog)
    elapsed = perf_counter() - start
    size = sys.getsizeof(index.postings) + sum(map(sys.getsizeof, index.postings.values()))
    print(f"\n{len(catalog.tracks):,} tracks, index build {elapsed:.3f} s, "
          f"extra posting storage {size / 2**20:.2f} MiB")
    print("query,posting visits,matched tracks,scan ms,index ms")
    for query in QUERIES:
        scan = full_scan(catalog, query)
        actual = index.search(query)
        if scan.scores != actual.scores or scan.top() != actual.top():
            raise AssertionError(f"Ranking mismatch for {query}")
        visits = sum(len(index.postings[t]) for t in terms_for(query))
        times = {"scan": [], "index": []}
        for run in range(REPEATS):
            order = ("scan", "index") if run % 2 == 0 else ("index", "scan")
            for method in order:
                start = perf_counter()
                if method == "scan":
                    full_scan(catalog, query).top()
                else:
                    index.search(query).top()
                times[method].append((perf_counter() - start) * 1000)
        print(f"{query},{visits},{len(scan.scores)},"
              f"{median(times['scan']):.3f},{median(times['index']):.3f}", flush=True)


if __name__ == "__main__":
    print(platform.python_version(), platform.system(), platform.machine())
    start = perf_counter()
    entire = load_catalog()
    print(f"Load, join and shared IDF {perf_counter() - start:.3f} s", flush=True)
    for size in (5000, 50000):
        measure(Catalog(entire.tracks[:size]))
    measure(entire)
