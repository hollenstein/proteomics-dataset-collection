import dataclasses
import hashlib
import json

import pytest

from pdc import DocumentError, HashMismatchError, fetch_dataset, fetch_file, load_manifest

FILES = {"raw/a.raw": b"raw bytes", "fasta/b.fasta": b">protein\nPEPTIDE\n"}


def make_dataset(tmp_path, files=FILES, sha256=None):
    """Write the files as local sources and load a manifest that lists them."""
    sources = []
    for i, (path, content) in enumerate(files.items()):
        source_file = tmp_path / "sources" / f"{i}.bin"
        source_file.parent.mkdir(parents=True, exist_ok=True)
        source_file.write_bytes(content)
        sources.append(
            {
                "url": source_file.as_uri(),
                "sha256": sha256 or hashlib.sha256(content).hexdigest(),
                "size": len(content),
                "path": path,
            }
        )
    manifest = {"schema": "0.1", "id": "ds", "version": "0.1.0", "sources": sources}
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(manifest))
    return load_manifest(manifest_path)


@pytest.mark.parametrize(
    ("collection", "folder_name"), [(None, "_local"), ("tiny-raw", "tiny-raw")]
)
def test_fetch_dataset(tmp_path, cache_dir, collection, folder_name):
    ds = dataclasses.replace(make_dataset(tmp_path), collection=collection)
    folder = fetch_dataset(ds)
    assert folder == cache_dir / "datasets" / folder_name / "ds" / "0.1.0"
    for path, content in FILES.items():
        assert (folder / path).read_bytes() == content


def test_fetch_dataset_skips_present_files(tmp_path):
    ds = make_dataset(tmp_path)
    folder = fetch_dataset(ds)
    for source_file in (tmp_path / "sources").iterdir():
        source_file.unlink()
    assert fetch_dataset(ds) == folder


def test_fetch_file_fetches_only_that_file(tmp_path, cache_dir):
    folder = cache_dir / "datasets" / "_local" / "ds" / "0.1.0"
    path = fetch_file(make_dataset(tmp_path), "raw/a.raw")
    assert path == folder / "raw" / "a.raw"
    assert path.read_bytes() == FILES["raw/a.raw"]
    assert not (folder / "fasta" / "b.fasta").exists()


def test_fetch_file_rejects_unknown_path(tmp_path):
    with pytest.raises(ValueError, match="raw/missing.raw"):
        fetch_file(make_dataset(tmp_path), "raw/missing.raw")


def test_hash_mismatch_leaves_no_file(tmp_path, cache_dir):
    content = b"raw bytes"
    ds = make_dataset(tmp_path, files={"raw/a.raw": content}, sha256="0" * 64)
    with pytest.raises(HashMismatchError) as excinfo:
        fetch_dataset(ds)
    message = str(excinfo.value)
    assert "raw/a.raw" in message
    assert "0" * 64 in message
    assert hashlib.sha256(content).hexdigest() in message
    assert list((cache_dir / "tmp").iterdir()) == []
    assert not (cache_dir / "datasets" / "_local" / "ds" / "0.1.0" / "raw" / "a.raw").exists()


@pytest.mark.parametrize("path", ["../evil", "raw/../../evil", "{tmp}/evil", "."])
def test_target_path_outside_dataset_folder_is_rejected(tmp_path, cache_dir, path):
    path = path.format(tmp=tmp_path.as_posix())
    ds = make_dataset(tmp_path, files={"raw/a.raw": b"ok", path: b"evil"})
    with pytest.raises(DocumentError, match="ds@0.1.0"):
        fetch_dataset(ds)
    assert not (cache_dir / "tmp").exists()
