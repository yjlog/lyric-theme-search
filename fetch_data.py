"""Download and verify the three research files without executing archive contents."""

from hashlib import sha256
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

DATA = Path(__file__).resolve().parent / "data"
MSD = "http://millionsongdataset.com/sites/default/files/AdditionalFiles/"
FILES = {
    "mxm_dataset_train.txt": (
        MSD + "mxm_dataset_train.txt.zip",
        "d4ab4c245379625515d70318aa13f0150303cbf8c01d13ad1cf4b40713a1fc77",
    ),
    "msd_tagtraum_cd2c.cls": (
        "https://www.tagtraum.com/genres/msd_tagtraum_cd2c.cls.zip",
        "a2e016608bab1979506e3b1b04bb1aad59d872f9f14ecafa2c7223b25a6f3048",
    ),
    "unique_tracks.txt": (
        MSD + "unique_tracks.txt",
        "f9bb19e7f5d39b22c958a3653f0fac60411fb0e4f0405f5a547d613d81adaa3a",
    ),
}


def checksum(path: Path) -> str:
    """Hash uncompressed bytes so a repacked archive still verifies."""
    digest = sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(path: Path, url: str, expected: str) -> None:
    """Install a validated file atomically. A failed retry preserves the old copy."""
    if path.is_file() and checksum(path) == expected:
        return
    with TemporaryDirectory(dir=path.parent) as work:
        download = Path(work) / "download"
        with urlopen(url, timeout=90) as response, download.open("wb") as out:
            copyfileobj(response, out)
        if url.endswith(".zip"):
            raw = Path(work) / path.name
            with ZipFile(download) as archive, archive.open(path.name) as zipped:
                with raw.open("wb") as out:
                    copyfileobj(zipped, out)
        else:
            raw = download
        if checksum(raw) != expected:
            raise ValueError(f"Unexpected data in {path.name}. Check source or retry.")
        raw.replace(path)


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    for filename, (url, expected) in FILES.items():
        print(f"Checking {filename} ...", flush=True)
        fetch(DATA / filename, url, expected)
    print("Verified all three files.")
