"""Dataclasses for the three documents, and loaders that validate them.

The loaders parse content that was already read (bytes or text), so callers
can hash exactly the bytes they parse. A document that is not JSON or does
not match its schema raises ``DocumentError``.
"""

import json
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from pathlib import Path

import jsonschema


class DocumentError(ValueError):
    """A document is not valid JSON, does not match its schema, or has invalid content."""


@dataclass(frozen=True)
class CollectionEntry:
    """A collection listed in the registry index."""

    id: str
    url: str
    sha256: str


@dataclass(frozen=True)
class RegistryIndex:
    """The registry index: the list of all collections."""

    schema: str
    collections: tuple[CollectionEntry, ...]


@dataclass(frozen=True)
class DatasetEntry:
    """A dataset version listed in a collection index."""

    id: str
    version: str
    url: str
    sha256: str


@dataclass(frozen=True)
class CollectionIndex:
    """A collection index: the list of the datasets of one collection."""

    schema: str
    id: str
    datasets: tuple[DatasetEntry, ...]


@dataclass(frozen=True)
class Source:
    """A plain file of a dataset and its target path in the dataset folder."""

    url: str
    sha256: str
    size: int
    path: str


@dataclass(frozen=True)
class Manifest:
    """A dataset manifest: one version of one dataset."""

    schema: str
    id: str
    version: str
    sources: tuple[Source, ...]


@dataclass(frozen=True)
class Dataset:
    """A dataset manifest and the collection it belongs to.

    ``collection`` is ``None`` for a manifest loaded with ``load_manifest``.
    """

    manifest: Manifest
    collection: str | None


@cache
def _schema(name: str) -> dict:
    return json.loads(files("pdc").joinpath("schemas", f"{name}.json").read_text("utf-8"))


def _validated(content: bytes | str, schema_name: str, source: str) -> dict:
    kind = schema_name.replace("-", " ")
    try:
        data = json.loads(content)
    except json.JSONDecodeError as err:
        raise DocumentError(f"Invalid {kind} {source}: not valid JSON: {err}") from err
    try:
        jsonschema.validate(data, _schema(schema_name))
    except jsonschema.ValidationError as err:
        raise DocumentError(
            f"Invalid {kind} {source}: {err.json_path}: {err.message}"
        ) from err
    return data


def parse_registry_index(content: bytes | str, source: str) -> RegistryIndex:
    """Parse and validate a registry index; ``source`` names it in errors."""
    data = _validated(content, "registry-index", source)
    collections = tuple(CollectionEntry(**entry) for entry in data["collections"])
    return RegistryIndex(schema=data["schema"], collections=collections)


def parse_collection_index(content: bytes | str, source: str) -> CollectionIndex:
    """Parse and validate a collection index; ``source`` names it in errors."""
    data = _validated(content, "collection-index", source)
    datasets = tuple(DatasetEntry(**entry) for entry in data["datasets"])
    return CollectionIndex(schema=data["schema"], id=data["id"], datasets=datasets)


def parse_manifest(content: bytes | str, source: str) -> Manifest:
    """Parse and validate a dataset manifest; ``source`` names it in errors."""
    data = _validated(content, "manifest", source)
    sources = tuple(Source(**entry) for entry in data["sources"])
    return Manifest(
        schema=data["schema"], id=data["id"], version=data["version"], sources=sources
    )


def load_manifest(path: str | Path) -> Dataset:
    """Load a local manifest file. The dataset has no collection."""
    manifest = parse_manifest(Path(path).read_bytes(), source=str(path))
    return Dataset(manifest=manifest, collection=None)
