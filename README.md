# Lyric Theme Search

SI 507 individual capstone. The first check-in milestone loads a bounded sample of lyric word counts and joins it to genre labels by Million Song Dataset track ID.

1. Obtain `mxm_dataset_train.txt` from the [musiXmatch dataset page](https://millionsongdataset.com/musixmatch/) and `msd_tagtraum_cd2c.cls` from the [Tagtraum dataset page](https://www.tagtraum.com/msd_genre_datasets.html). Extract the files if needed.
2. With Python 3.10 or newer, run the loader from this folder. Replace the two paths with the locations of your downloaded files.

```sh
python load_data.py path/to/mxm_dataset_train.txt path/to/msd_tagtraum_cd2c.cls --limit 5000
```

The loader reads the first 5,000 track records and keeps the original vocabulary indices. It reports the number of tracks with a matching majority genre label. The local source files also exist under `SI630/proj/data` in this workspace.
