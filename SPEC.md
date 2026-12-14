# Lyric Theme Search

## 1. What the system claims

Given a short list of lyric words, the app ranks recordings that contain **at least one** of those words. A track's title, artist and genre identify the result. They add no points. The interface shows up to ten matches, optionally within one labeled genre. The inspection view explains any recording from the overall top ten. The comparison view counts all matches within each labeled genre, including tracks beyond the top ten.

The interface accepts up to 120 characters. Split on whitespace, lowercase each token, strip outer periods, commas, exclamation marks, question marks, semicolons, colons, double quotes and parentheses, discard empty tokens, remove duplicates and sort the distinct terms. A missing term contributes zero. A query with no matches returns an empty list. The suggestions for unknown terms never change the query. The published vocabulary contains stems. Matching is literal after normalization. The data cannot establish the order of words, their proximity, the mood of a track or its meaning.

For a word with positive count `c` on a track, let `df` count tracks containing that word in the entire loaded catalog of `N` recordings. Its contribution is

```text
(1 + ln(c)) * (1 + ln((N + 1) / (df + 1)))
```

Add the contributions in sorted term order. The logarithm limits the effect of a repeated chorus. A genre filter keeps the same global weights. Exclude zero scores, filter before truncation, rank by descending unrounded score and break exact ties by ascending MSD track ID. Return at most `k` tracks for positive integer `k`. The UI rounds scores to three decimals. Track details also list up to eight terms with the highest track weights, breaking ties alphabetically.

The genre rate is the number of **distinct matching tracks** with that label divided by **all catalog tracks with that label**. The comparison sorts by decreasing rate, then by genre name, and includes zero rates if any labeled match exists. Without labeled matches it shows a message. Label coverage is incomplete, so these rates describe the labeled subset.

## 2. Data contract

The downloader checks the three uncompressed hashes listed in [fetch_data.py](fetch_data.py) before installing the files. Inputs are UTF-8. A new version needs separate verification. The join uses the exact MSD track ID. The first two sources allow comments starting with `#` and blank lines.

| Source | Fields and transformation | Completeness and checks |
| --- | --- | --- |
| [musiXmatch training split](http://millionsongdataset.com/musixmatch/) | The single `%` line gives a comma-separated vocabulary. Read MSD ID, ignore MXM ID, then decode sparse one-based `index:count` pairs. Omitted terms have count zero. | Require unique track IDs, a nonempty vocabulary with distinct entries and at least one positive integer count per recording. Reject repeated or out-of-range indices. Use all 210,519 training tracks and 5,000 available terms. |
| [Tagtraum CD2C](https://www.tagtraum.com/msd_genre_datasets.html) | Read tab-separated ID and majority genre. Trim the label and ignore any minority vote. | The file assumes one row per ID. Conflicting labels raise an error. Unmatched or blank labels become unlabeled. Keep these tracks in search and exclude them from genre denominators. Of 191,401 labels, 73,659 join to this training split. |
| [MSD unique tracks](http://millionsongdataset.com/sites/default/files/AdditionalFiles/unique_tracks.txt) | Split each row at the first three `<SEP>` markers. Keep track ID, artist and title. Ignore the song ID. Trim display fields. | The source has one million IDs. Use only rows for lyric tracks and reject repeated matching IDs. Missing names fall back to the ID and “Unknown artist”. Distinct track IDs stay distinct, including covers. |

## 3. Algorithm and cost

A full scan checks each query word against every track's count dictionary. I chose an **inverted index** for repeated interactive queries. Each word maps to a compact array of positions in the catalog. One posting represents one distinct track containing that word. Looking up the original count by position avoids duplicating the counts. Adding contributions by position unifies tracks that match several words. Every positive term contribution corresponds to exactly one posting, so scanning those lists should give the same totals as consulting every recording.

Let `P` be the number of stored term-track pairs, `V` the vocabulary size, `q` the number of distinct query terms, `L` the sum of their posting lengths, `M` the number of matched tracks, `G` the number of genres and `d` a selected track's distinct word count. Costs assume expected constant-time hash operations and bounded token length.

| Operation | Full scan | Inverted index |
| --- | --- | --- |
| Parse and join, including metadata rows R, then compute IDF | O(R + N + P) | Same |
| Additional build and storage after the shared catalog | None | O(P + V) time and space |
| Normalize a query of length b | O(b + q log(q + 1)) | Same |
| Score nonempty query | O(Nq) | O(q + L) |
| Filter and select top k, then explain winners | O(M log(k + 1) + kq) | Same |
| Inspect a track by ID, then rank its words | O(1) lookup, O(d log(d + 1)) ordering | Same |
| Compare genres from matched positions | O(M + G log(G + 1)) | Same |

Both methods retain the catalog and use O(M) space for scores. A very common term can make L approach N for one word. In that case ranking and accumulation absorb much of the time, and a one-off search may favor the scan once construction is included.

**Measured comparison.** Windows x64, CPython 3.11.9. [benchmark.py](benchmark.py) takes the first 5,000 and 50,000 lyric rows and the full training split, recalculating IDF for each. Before timing each pair it verifies equality of all scores and top-ten results. The table reports median milliseconds over seven alternating runs per method, including query normalization, ranking and explanation. It excludes loading, one-time index construction and UI rendering.

| Tracks | Query | Postings visited | Unique matches | Scan (ms) | Index (ms) |
| ---: | --- | ---: | ---: | ---: | ---: |
| 5,000 | moonlight | 29 | 29 | 0.595 | 0.026 |
| 50,000 | moonlight | 312 | 312 | 14.050 | 0.190 |
| 210,519 | moonlight | 1,263 | 1,263 | 60.919 | 1.381 |
| 5,000 | night train | 954 | 935 | 1.162 | 0.393 |
| 50,000 | night train | 9,545 | 9,313 | 21.465 | 6.688 |
| 210,519 | night train | 40,251 | 39,253 | 98.453 | 39.762 |
| 210,519 | love | 65,235 | 65,235 | 91.782 | 52.284 |
| 210,519 | i | 154,156 | 154,156 | 114.303 | 87.575 |

The full catalog took 9.084 seconds to load, join and weight. Additional index construction cost 0.024, 0.209 and 0.885 seconds at the three sizes. Additional posting storage was 2.11, 16.32 and 66.79 MiB, measured with `sys.getsizeof` on the posting dictionary and its arrays. Shared strings and the base catalog are excluded. These are incremental storage measurements, not process peak memory.

For *moonlight*, visiting only 1,263 postings made the indexed search about 44 times as fast. For *i*, the ratio fell to about 1.3. At the observed *moonlight* timings, roughly 15 repeated queries save enough time to recover the index build. Hardware, cache state and query mix affect these numbers.

## 4. Falsification

If the index and a full scan return different track IDs or a different order for the same query, catalog and k, the ranking contract fails.
