import copy
import json
from dataclasses import asdict

import pytest

from pdc import Dataset, DocumentError, load_manifest
from pdc.documents import (
    CollectionIndex,
    Manifest,
    RegistryIndex,
    parse_collection_index,
    parse_manifest,
    parse_registry_index,
)

HASH = "0" * 64

REGISTRY = {
    "schema": "0.1",
    "collections": [{"id": "tiny-raw", "url": "collections/tiny-raw.json", "sha256": HASH}],
}
COLLECTION = {
    "schema": "0.1",
    "id": "tiny-raw",
    "datasets": [
        {"id": "ds", "version": "0.1.0", "url": "manifests/ds-0.1.0.json", "sha256": HASH}
    ],
}
MANIFEST = {
    "schema": "0.1",
    "id": "ds",
    "version": "0.1.0",
    "sources": [
        {"url": "https://example.org/a.raw", "sha256": HASH, "size": 3, "path": "raw/a.raw"}
    ],
}


@pytest.mark.parametrize(
    ("parse", "document", "cls"),
    [
        (parse_registry_index, REGISTRY, RegistryIndex),
        (parse_collection_index, COLLECTION, CollectionIndex),
        (parse_manifest, MANIFEST, Manifest),
    ],
)
def test_parse_valid_document(parse, document, cls):
    parsed = parse(json.dumps(document).encode(), source="doc.json")
    assert isinstance(parsed, cls)
    assert json.loads(json.dumps(asdict(parsed))) == document


def _invalid_manifests():
    without_source_hash = copy.deepcopy(MANIFEST)
    del without_source_hash["sources"][0]["sha256"]
    without_version = {key: value for key, value in MANIFEST.items() if key != "version"}
    version_with_path = {**MANIFEST, "version": "../.."}
    return [
        json.dumps(without_source_hash),
        json.dumps(without_version),
        json.dumps(version_with_path),
        "not json",
    ]


@pytest.mark.parametrize(
    "content",
    _invalid_manifests(),
    ids=["source-without-sha256", "without-version", "version-with-path", "not-json"],
)
def test_parse_manifest_rejects_invalid(content):
    with pytest.raises(DocumentError, match="m.json"):
        parse_manifest(content, source="m.json")


def test_load_manifest_has_no_collection(tmp_path):
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(MANIFEST))
    dataset = load_manifest(path)
    assert isinstance(dataset, Dataset)
    assert dataset.collection is None
