# Lyric Theme Search

**Zi Meng, SI 507 capstone** · Fall 2026

Suppose I remember a train at night but have forgotten the song title. Which recordings use those words most prominently? This Streamlit app searches the published word counts of 210,519 songs, explains each score and compares the share of matching tracks across 15 genres.

## Run from a fresh clone

Use 64-bit CPython 3.11 and Git. Clone with an account that has access to this private repository. Run commands from the repository root. The first download needs internet access. Allow about 200 MB for the uncompressed research data and a few GB of available RAM for the full app.

```sh
git clone https://github.com/yjlog/lyric-theme-search.git
cd lyric-theme-search
```

**Windows PowerShell**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe fetch_data.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

**macOS or Linux**

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python fetch_data.py
python -m pytest -q
python -m streamlit run app.py
```

Open the Local URL printed by Streamlit. The initial load builds a shared index in memory and can take several seconds. Stop the server with Ctrl+C. Run the commands below with the same environment's Python. In Windows PowerShell, replace `python` with `.\.venv\Scripts\python.exe`.

## A search to try

1. In **Search results**, enter `night train` and press Enter. There are 39,253 tracks with either word. Visage's *Night Train* comes first. Filter by Rock for a separate top ten.
2. In **Track details**, inspect the overall winner. The word *train* appears in 4,249 tracks compared with 36,002 for *night*. The rarer word accounts for 20.057 of the 31.244 points despite nearly equal counts in this recording.
3. In **Compare genres**, Country has the largest share (1,409 of 4,307, or 32.7%). Rock has more matches (7,376) across a larger catalog (36,982). This comparison covers every labeled match, independent of the ranking filter.

The vocabulary contains stems. Try `home`, `moonlight` or `night dream`. Exact phrases and synonyms are outside the search contract.

## Check the evidence

```sh
python -m pytest -q tests/test_ranking.py::test_two_term_ranking
python benchmark.py
```

The first command tests a ranking that a last-term-only implementation gets wrong. The benchmark reports index build time, additional posting storage and median query times for three catalog sizes. It checks every matching score and the top ten against a full scan before timing. See [SPEC.md](SPEC.md) for the formula, the measured results and a falsifiable claim. [AI_LOG.md](AI_LOG.md) records model assistance.

## Data and recovery

The downloader checks SHA-256 hashes of the extracted data. A repeat run reuses verified files. The original MSD server serves these files over HTTP. If a network blocks that URL, download the same files on a network that permits it and place the extracted files in `data/` with the exact names below. Rerun `python fetch_data.py` to verify them. Two integration tests skip until all three files exist. The running app needs no network service or API key.

- [musiXmatch training counts](http://millionsongdataset.com/sites/default/files/AdditionalFiles/mxm_dataset_train.txt.zip) — `mxm_dataset_train.txt`
- [Tagtraum CD2C](https://www.tagtraum.com/genres/msd_tagtraum_cd2c.cls.zip) — `msd_tagtraum_cd2c.cls`
- [Million Song Dataset metadata](http://millionsongdataset.com/sites/default/files/AdditionalFiles/unique_tracks.txt) — `unique_tracks.txt`

For noncommercial academic research. Source credits go to Bertin-Mahieux et al., *The Million Song Dataset* (ISMIR 2011), [musiXmatch and the MSD team](http://millionsongdataset.com/musixmatch/), and Hendrik Schreiber, [*Improving Genre Annotations for the Million Song Dataset*](https://www.tagtraum.com/msd_genre_datasets.html) (ISMIR 2015).
