from pathlib import Path

import pytest

import pdc.fetch
from pdc import resolve
from pdc.cli import main

EXAMPLE_ID = "tiny-raw/thermo-exploris480-dia@0.1.0"
RAW_PATH = "raw/exploris480_ms1_dia_3cycles.raw"


@pytest.fixture
def fake_download(monkeypatch):
    """Replace the download with an empty file that reports the expected hash."""
    hashes = {source.url: source.sha256 for source in resolve(EXAMPLE_ID).manifest.sources}

    def download(url, dest):
        dest.write_bytes(b"")
        return hashes[url]

    monkeypatch.setattr(pdc.fetch, "download", download)


def test_list(capsys):
    main(["list"])
    assert capsys.readouterr().out == f"{EXAMPLE_ID}\n"


@pytest.mark.parametrize(
    ("path_arg", "expected"),
    [([], "."), ([RAW_PATH], RAW_PATH)],
    ids=["dataset", "file"],
)
def test_fetch_prints_path(capsys, cache_dir, fake_download, path_arg, expected):
    main(["fetch", EXAMPLE_ID, *path_arg])
    printed = Path(capsys.readouterr().out.strip())
    folder = cache_dir / "datasets" / "tiny-raw" / "thermo-exploris480-dia" / "0.1.0"
    assert printed == folder / expected
    assert printed.exists()
