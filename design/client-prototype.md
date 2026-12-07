# Python client: minimal prototype

> **Status: draft, 2026-12-07.** A plan for a minimal prototype of the client. It is a showcase and a way to explore the client design, not the final client.

## Goal

Show the whole path in a few hundred lines of code: from a dataset identifier, through the registry, the collection index and the manifest, to verified files in a dataset folder. Anything not needed for that path is left out.

## What the prototype does

- **Load documents.** It reads the registry index, collection indexes and dataset manifests, and validates each one against a small JSON Schema.
- **Resolve a dataset.** `resolve("tiny-raw/thermo-exploris480-dia@0.1.0")` goes from the registry to the collection index to the manifest. The version is required. The client checks the SHA-256 hash of each collection index and manifest against the entry that points to it.
- **Load a local manifest.** `load_manifest(path)` reads a manifest without a registry. Such a manifest has no collection; its files go to `<cache>/datasets/_local/<dataset>/<version>/`.
- **Fetch files.**
  - `fetch_dataset(ds)` downloads every source, checks its SHA-256 hash and puts it at its target path. It returns the dataset folder.
  - `fetch_file(ds, path)` does the same for one file and returns its path.
  - Sources are plain files only. Archive sources (zip with selected members) are left out, because the example data doesn't need them.
- **List datasets.** `list_datasets()` returns the identifiers (`collection/dataset@version`) of all datasets of all collections, from the indexes only.
- **CLI.** `pdc list` and `pdc fetch ID [PATH]`.

All functions take a `Dataset` object, which `resolve` and `load_manifest` return. So a later version can accept identifier strings without breaking anything.

## Documents are local, downloads are real

**Documents.** The registry index, collection index and manifests ship with the library in `src/pdc/examples/`. One function, `read_document(url)`, loads them from there; URLs between documents are paths relative to that folder. It is a mock for the later hosted documents (for example on Zenodo), and the only place that knows where documents come from.

**Data files.** Sources are downloaded for real over HTTPS with `urllib` from the standard library: streamed to a temporary file, hashed while writing, checked against the manifest, then renamed to the target path. The example dataset uses two real, small files from public GitHub repositories, pinned to a commit so they cannot change:

| Target path | Source | Size | SHA-256 |
| --- | --- | --- | --- |
| `raw/exploris480_ms1_dia_3cycles.raw` | [maxperutzlabs-ms/rawtrace-qc @ c1d8162](https://raw.githubusercontent.com/maxperutzlabs-ms/rawtrace-qc/c1d8162a8a9734dd748af303ea375e7cbe9cd4eb/tests/data/thermo/exploris480_ms1_dia_3cycles.raw) | 6400573 | `581fec9dbc70b5d57d59cf55c0d9e9a71ee5797602c2395249a333f228520dd6` |
| `fasta/contaminants_2026_01.fasta` | [maxperutzlabs-ms/perutz-ms-contaminants @ 10ccd54](https://raw.githubusercontent.com/maxperutzlabs-ms/perutz-ms-contaminants/10ccd5489bf1167b644bed89e271d9731cf63219/contaminants_2026_01.fasta) | 184092 | `bfa25172681ea8960e3b67d5119cc0b1a464fe69074fb8d66b025a8fc5366a86` |

Both are in one dataset, `tiny-raw/thermo-exploris480-dia@0.1.0`. Hashes and sizes were computed from the downloaded bytes on 2026-12-07.

**Hashes of the documents.** The collection index and the manifest are referenced by their own SHA-256 hash. A small script, `tools/update_hashes.py`, writes these hashes into the documents that point to them, so nobody computes them by hand. The examples folder is marked `-text` in `.gitattributes`, so Git's line-ending conversion cannot change the bytes.

**Tests** don't need the network. `urllib` also opens `file://` URLs, so tests use a local manifest whose sources are temporary local files. One test, marked as needing the network, downloads the real example dataset.

## Documents

Registry index:

```json
{ "schema": "0.1",
  "collections": [ { "id": "tiny-raw", "url": "collections/tiny-raw.json", "sha256": "…" } ] }
```

Collection index:

```json
{ "schema": "0.1", "id": "tiny-raw",
  "datasets": [ { "id": "thermo-exploris480-dia", "version": "0.1.0",
                  "url": "manifests/thermo-exploris480-dia-0.1.0.json", "sha256": "…" } ] }
```

Manifest: the one from the [design overview](overview.md), with plain sources only:

```json
{ "schema": "0.1", "id": "thermo-exploris480-dia", "version": "0.1.0",
  "sources": [ { "url": "https://raw.githubusercontent.com/…", "sha256": "581f…", "size": 6400573,
                 "path": "raw/exploris480_ms1_dia_3cycles.raw" } ] }
```

## Cache

There is one fixed cache folder, the user cache directory from `platformdirs` (`platformdirs.user_cache_dir("pdc", appauthor=False)`):

```
<cache>/tmp/                                         partial downloads
<cache>/datasets/<collection>/<dataset>/<version>/   the dataset with its real layout
```

- A file counts as present if it exists at its target path. Files are downloaded to `tmp/` and renamed after the hash check, so a failed fetch leaves no broken file behind. There is no separate source store: with plain sources only, it would just be a second copy.
- On a hash mismatch, the client deletes the file and raises an error that names the file and the expected and actual hash.
- Target paths are checked to be relative and to stay inside the dataset folder.

## Package layout

```
client/
  pyproject.toml            uv; dependencies: jsonschema, platformdirs; dev: pytest
  src/pdc/
    __init__.py             public API
    documents.py            dataclasses for the three documents, loading, schema validation
    schemas/                three JSON Schemas
    remote.py               read_document() (mock, local) and download() (real, urllib)
    fetch.py                resolve, fetch_dataset, fetch_file, list_datasets, hashing
    cli.py                  argparse
    examples/               the bundled registry index, collection index and manifest
  tools/update_hashes.py
  tests/
```

## Not in the prototype

Hosted documents, archive sources (zip), a source store, retries, FTP, a configurable cache, "latest" versions, withdrawals, export, directory fetch, offline mode, file locks, hardlinks, clearing the cache, descriptive metadata and the curation tooling beyond `tools/update_hashes.py`. Each can be added on top of this structure when it is needed.

## Open decisions for the final client

- **Manifests and collections from outside the registry.** The final client must work with manifests and collections that don't come from the managed registry. Any user or consumer library should be able to define its own collections and manifests and hand them to the client, for example by registering them at runtime. Questions to answer:
  - How are such datasets identified, and could their identifiers clash with registry datasets?
  - Where do they go in the cache?
  - What happens when a local manifest changes but keeps its version?
  - Can a consumer library ship its own collection index, or even a whole registry?

  The prototype takes the simplest option: a manifest from `load_manifest` has no collection, and its files go to `_local/<dataset>/<version>/`. Use the prototype to find out what is missing.
