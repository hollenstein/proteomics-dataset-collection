"""Write the SHA-256 hashes of the example documents into the documents that point to them.

First the hash of each manifest goes into its collection index, then the hash
of each updated collection index goes into the registry index. Hashes are
computed from the bytes as written to disk. Every document is validated with
the loaders of the package before it is used. Run from ``client/``:

    uv run tools/update_hashes.py
"""

import hashlib
import json
from pathlib import Path

from pdc.documents import parse_collection_index, parse_manifest, parse_registry_index

EXAMPLES = Path(__file__).resolve().parent.parent / "src" / "pdc" / "examples"


def write_json(path: Path, data: dict) -> bytes:
    """Write ``data`` with a fixed format and return the bytes written."""
    content = json.dumps(data, indent=2) + "\n"
    path.write_text(content, encoding="utf-8", newline="\n")
    return path.read_bytes()


def main() -> None:
    registry_path = EXAMPLES / "registry.json"
    registry_bytes = registry_path.read_bytes()
    parse_registry_index(registry_bytes, source=str(registry_path))
    registry = json.loads(registry_bytes)
    for collection_entry in registry["collections"]:
        collection_path = EXAMPLES / collection_entry["url"]
        collection_bytes = collection_path.read_bytes()
        parse_collection_index(collection_bytes, source=str(collection_path))
        collection = json.loads(collection_bytes)
        for dataset_entry in collection["datasets"]:
            manifest_path = EXAMPLES / dataset_entry["url"]
            manifest_bytes = manifest_path.read_bytes()
            parse_manifest(manifest_bytes, source=str(manifest_path))
            dataset_entry["sha256"] = hashlib.sha256(manifest_bytes).hexdigest()
        collection_bytes = write_json(collection_path, collection)
        collection_entry["sha256"] = hashlib.sha256(collection_bytes).hexdigest()
    write_json(registry_path, registry)


if __name__ == "__main__":
    main()
