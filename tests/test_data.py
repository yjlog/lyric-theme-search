"""The loaders should reject damaged records without dropping valid unlabeled songs."""

import pytest

from catalog import Catalog, Track
from fetch_data import fetch
from load_data import lyric_rows, load_catalog, load_genres


def test_join_by_track_id_and_missing_metadata(tmp_path):
    (tmp_path / "mxm_dataset_train.txt").write_text(
        "# sample\n%night,train\nB,1,2:8\nA,2,1:3,2:1\nC,3,1:1\n")
    (tmp_path / "unique_tracks.txt").write_text(
        "A<SEP>S1<SEP>Group<SEP>Ride\nB<SEP>S2<SEP>Solo<SEP>Blue\n")
    (tmp_path / "msd_tagtraum_cd2c.cls").write_text("# labels\nX\tMetal\nA\tRock\tPop\n")
    catalog = load_catalog(tmp_path)
    assert len(catalog.tracks) == 3
    assert catalog.by_id["A"].genre == "Rock"
    assert catalog.by_id["B"].counts == {"train": 8}
    assert catalog.by_id["B"].title == "Blue"
    assert catalog.by_id["C"].title == "C"
    assert catalog.by_id["C"].genre is None
    assert catalog.by_id["A"].strongest_terms(catalog.idf, 1)[0][0] == "night"
    assert len(load_catalog(tmp_path, 2).tracks) == 2


@pytest.mark.parametrize("text", [
    "", "A,1,1:2", "%a,a\nA,1,1:2", "%a\n%b\nA,1,1:2", "%a\nA,1,0:1",
    "%a\nA,1,1:0", "%a\nA,1,2:1", "%a\nA,1,1:2,1:2", "%a\nA,1,1:1\nA,2,1:1",
    "%a\nA,1,1:-3", "%a\nA,1,1:bad", "%a\nA,1",
])
def test_malformed_lyrics(tmp_path, text):
    path = tmp_path / "lyrics"
    path.write_text(text)
    with pytest.raises(ValueError):
        list(lyric_rows(path))


def test_reject_conflicting_labels(tmp_path):
    path = tmp_path / "genres"
    path.write_text("A\tRock\nA\tRap\n")
    with pytest.raises(ValueError, match="duplicate"):
        load_genres(path)


def test_invariants_and_snapshot():
    counts = {"night": 1}
    track = Track("A", "T", "B", None, counts)
    counts.clear()
    assert track.counts["night"] == 1
    with pytest.raises(TypeError):
        track.counts["night"] = 9
    with pytest.raises(ValueError):
        Catalog([track, track])
    with pytest.raises(ValueError):
        Catalog([])
    with pytest.raises(ValueError):
        Track("B", "T", "A", None, {"night": 0})


def test_bad_download_does_not_replace_existing_file(tmp_path):
    bad = tmp_path / "corrupt"
    bad.write_bytes(b"broken")
    path = tmp_path / "data"
    path.write_bytes(b"previous")
    with pytest.raises(ValueError, match="Unexpected"):
        fetch(path, bad.as_uri(), "0" * 64)
    assert path.read_bytes() == b"previous"
