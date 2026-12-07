"""Fetching dataset files into the cache.

Layout of the cache folder:

    <cache>/tmp/                                         partial downloads
    <cache>/datasets/<collection>/<dataset>/<version>/   the dataset files

A file counts as present if it exists at its target path. Files are downloaded
to ``tmp/`` and renamed to their target path only after the hash check.
"""

import os
import tempfile
from pathlib import Path

import platformdirs

from pdc.documents import Dataset, DocumentError, Source
from pdc.remote import download

CACHE_DIR = Path(platformdirs.user_cache_dir("pdc", appauthor=False))
"""The cache folder. Read when a function runs, so tests can replace it."""

LOCAL_COLLECTION = "_local"
"""Folder name used instead of a collection for manifests from ``load_manifest``."""


class HashMismatchError(Exception):
    """The SHA-256 hash of downloaded bytes does not match the expected hash."""

    def __init__(self, name: str, expected: str, actual: str):
        super().__init__(f"SHA-256 mismatch for {name}: expected {expected}, got {actual}")


def fetch_dataset(ds: Dataset) -> Path:
    """Download every file of the dataset that is not present yet.

    All target paths are checked before the first download. Returns the
    dataset folder.
    """
    targets = [_target_path(ds, source.path) for source in ds.manifest.sources]
    for source, target in zip(ds.manifest.sources, targets):
        _fetch_source(source, target)
    return _dataset_folder(ds)


def fetch_file(ds: Dataset, path: str) -> Path:
    """Download one file of the dataset if it is not present yet.

    ``path`` is the target path of the file as listed in the manifest. Returns
    the path of the file in the dataset folder.
    """
    for source in ds.manifest.sources:
        if source.path == path:
            return _fetch_source(source, _target_path(ds, path))
    raise ValueError(
        f"{path!r} is not a file of dataset {ds.manifest.id}@{ds.manifest.version}"
    )


def _dataset_folder(ds: Dataset) -> Path:
    collection = ds.collection if ds.collection is not None else LOCAL_COLLECTION
    return CACHE_DIR / "datasets" / collection / ds.manifest.id / ds.manifest.version


def _target_path(ds: Dataset, path: str) -> Path:
    """Return the target path of a file, checking that it stays inside the dataset folder.

    Resolved paths are compared, so ``..`` parts and absolute paths (including
    Windows drive paths such as ``C:/x``) are rejected.
    """
    folder = _dataset_folder(ds)
    target = folder / path
    resolved_folder = folder.resolve()
    resolved_target = target.resolve()
    if resolved_target == resolved_folder or not resolved_target.is_relative_to(
        resolved_folder
    ):
        raise DocumentError(
            f"Invalid manifest of {ds.manifest.id}@{ds.manifest.version}: "
            f"source path {path!r} is not inside the dataset folder"
        )
    return target


def _fetch_source(source: Source, target: Path) -> Path:
    if target.exists():
        return target
    tmp_dir = CACHE_DIR / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=tmp_dir)
    os.close(fd)
    tmp = Path(name)
    try:
        actual = download(source.url, tmp)
        if actual != source.sha256:
            raise HashMismatchError(f"{source.path} ({source.url})", source.sha256, actual)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp.replace(target)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    return target
