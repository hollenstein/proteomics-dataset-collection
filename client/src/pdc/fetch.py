"""Resolving dataset identifiers and fetching dataset files into the cache.

Identifiers have the form ``collection/dataset@version``. They are resolved
through the registry index and the collection index to the manifest; the
SHA-256 of each collection index and manifest is checked against the entry
that points to it.

Layout of the cache folder:

    <cache>/tmp/                                         partial downloads
    <cache>/datasets/<collection>/<dataset>/<version>/   the dataset files

A file counts as present if it exists at its target path. Files are downloaded
to ``tmp/`` and renamed to their target path only after the hash check.
"""

import hashlib
import os
import tempfile
from pathlib import Path

import platformdirs

from pdc.documents import (
    CollectionEntry,
    CollectionIndex,
    Dataset,
    DocumentError,
    RegistryIndex,
    Source,
    parse_collection_index,
    parse_manifest,
    parse_registry_index,
)
from pdc.remote import download, read_document

CACHE_DIR = Path(platformdirs.user_cache_dir("pdc", appauthor=False))
"""The cache folder. Read when a function runs, so tests can replace it."""

REGISTRY_URL = "registry.json"
"""URL of the registry index, as understood by ``read_document``."""

LOCAL_COLLECTION = "_local"
"""Folder name used instead of a collection for manifests from ``load_manifest``."""


class HashMismatchError(Exception):
    """The SHA-256 hash of a file or document does not match the expected hash."""

    def __init__(self, name: str, expected: str, actual: str):
        super().__init__(f"SHA-256 mismatch for {name}: expected {expected}, got {actual}")


def resolve(identifier: str) -> Dataset:
    """Return the dataset ``collection/dataset@version`` from the registry.

    The version is required. Raises ``ValueError`` if the identifier is
    malformed or not listed in the indexes, and ``HashMismatchError`` if a
    collection index or manifest does not match its stored hash.
    """
    collection_id, _, rest = identifier.partition("/")
    dataset_id, _, version = rest.partition("@")
    if not (collection_id and dataset_id and version):
        raise ValueError(
            f"Invalid dataset identifier {identifier!r}: "
            "expected 'collection/dataset@version' (the version is required)"
        )
    for collection_entry in _read_registry().collections:
        if collection_entry.id == collection_id:
            break
    else:
        raise ValueError(
            f"Unknown dataset {identifier!r}: "
            f"no collection {collection_id!r} in the registry"
        )
    for entry in _read_collection_index(collection_entry).datasets:
        if entry.id == dataset_id and entry.version == version:
            content = _read_verified(entry.url, entry.sha256)
            manifest = parse_manifest(content, source=entry.url)
            return Dataset(manifest=manifest, collection=collection_id)
    raise ValueError(
        f"Unknown dataset {identifier!r}: collection {collection_id!r} "
        f"has no dataset {dataset_id!r} with version {version!r}"
    )


def list_datasets() -> list[str]:
    """Return the identifiers ``collection/dataset@version`` of all datasets.

    Reads only the registry index and the collection indexes, not the manifests.
    """
    return [
        f"{collection_entry.id}/{entry.id}@{entry.version}"
        for collection_entry in _read_registry().collections
        for entry in _read_collection_index(collection_entry).datasets
    ]


def _read_registry() -> RegistryIndex:
    return parse_registry_index(read_document(REGISTRY_URL), source=REGISTRY_URL)


def _read_collection_index(entry: CollectionEntry) -> CollectionIndex:
    content = _read_verified(entry.url, entry.sha256)
    return parse_collection_index(content, source=entry.url)


def _read_verified(url: str, sha256: str) -> bytes:
    """Return the bytes of the document at ``url`` after checking their SHA-256."""
    content = read_document(url)
    actual = hashlib.sha256(content).hexdigest()
    if actual != sha256:
        raise HashMismatchError(url, sha256, actual)
    return content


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
