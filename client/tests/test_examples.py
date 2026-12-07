import hashlib

from pdc.documents import parse_collection_index, parse_manifest, parse_registry_index
from pdc.remote import read_document


def test_example_documents_load_and_hashes_match():
    registry = parse_registry_index(read_document("registry.json"), source="registry.json")
    manifests = []
    for collection_entry in registry.collections:
        collection_bytes = read_document(collection_entry.url)
        assert hashlib.sha256(collection_bytes).hexdigest() == collection_entry.sha256
        collection = parse_collection_index(collection_bytes, source=collection_entry.url)
        for dataset_entry in collection.datasets:
            manifest_bytes = read_document(dataset_entry.url)
            assert hashlib.sha256(manifest_bytes).hexdigest() == dataset_entry.sha256
            manifests.append(parse_manifest(manifest_bytes, source=dataset_entry.url))
    assert [(m.id, m.version) for m in manifests] == [("thermo-exploris480-dia", "0.1.0")]
