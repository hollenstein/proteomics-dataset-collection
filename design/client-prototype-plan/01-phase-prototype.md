# Proteomics Dataset Collection: phase plan for the minimal client prototype

Created 2026-12-07. Status: active. One step = one commit. This phase plan is the hand-over document between sessions; implement it with `<mm>/skills/implement-step/SKILL.md`. Single phase, so there is no roadmap and no `decisions.md`; decisions are in "Decided" below.

## Context

**Goal.**
- A minimal Python client prototype that shows the whole path in a few hundred lines: from a dataset identifier, through the registry index, the collection index and the manifest, to verified files in a dataset folder.
- It is a showcase and a way to explore the client design, not the final client. The scope document is `design/client-prototype.md`; the background is `design/overview.md`.

**Repo.** `D:\development\applications\proteomics-dataset-collection`, branch `client-prototype`, GitHub `hollenstein/proteomics-dataset-collection`. Today it has only design documents and no code, and no `AGENTS.md`.

**Constraints.**
- The scope is exactly `design/client-prototype.md`. No features, options or robustness beyond it. If something seems missing, add a question here instead of building it.
- Dependencies: `jsonschema` and `platformdirs`; `pytest` as a dev dependency. Downloads use the standard library (`urllib`). No other dependencies.
- Commit messages: `type(scope): summary`, as in the existing history (`docs(design): ...`). Use the scope `client`.

**Not planned.**
- Everything under "Not in the prototype" in `design/client-prototype.md`: hosted documents, archive sources (zip), a source store, retries, FTP, a configurable cache, "latest" versions, withdrawals, export, directory fetch, offline mode, file locks, hardlinks, clearing the cache, descriptive metadata and curation tooling beyond `tools/update_hashes.py`.
- Zip sources in particular were planned in an earlier draft and dropped by the owner (see Decided): no `archive`/`extract` in the manifest schema, no extraction code.
- The final design for manifests and collections from outside the registry ("Open decisions for the final client" in the scope document). The prototype takes only the simple `_local` option.
- Also deliberately not handled, because the scope document does not ask for it: size checks against the `size` fields (the schema still requires `size`); semantic manifest rules beyond the schema and the target path check (for example unique target paths, or a manifest `id` that differs from its collection index entry); re-verifying files that are already present; friendly CLI error output and friendly download errors (exceptions such as `urllib.error.HTTPError` show as tracebacks); publishing the package.

**Facts and code map.**
- Package layout is fixed by the scope document, section "Package layout": `client/pyproject.toml`, `client/src/pdc/` with `__init__.py`, `documents.py`, `schemas/`, `remote.py` (`read_document`, `download`), `fetch.py`, `cli.py`, `examples/`, plus `client/tools/update_hashes.py` and `client/tests/`.
- Document formats: scope document, section "Documents", and `design/overview.md`, section "The dataset manifest", without the archive form. Every source has `url`, `sha256`, `size` and `path`.
- The example dataset `tiny-raw/thermo-exploris480-dia@0.1.0` has two real files from public GitHub repos, pinned to commits. The owner downloaded them and computed the hashes on 2026-12-07; the sizes match the GitHub API. The manifest copies these values; nobody recomputes them:

  | Target path | URL | Size | SHA-256 |
  | --- | --- | --- | --- |
  | `raw/exploris480_ms1_dia_3cycles.raw` | `https://raw.githubusercontent.com/maxperutzlabs-ms/rawtrace-qc/c1d8162a8a9734dd748af303ea375e7cbe9cd4eb/tests/data/thermo/exploris480_ms1_dia_3cycles.raw` | 6400573 | `581fec9dbc70b5d57d59cf55c0d9e9a71ee5797602c2395249a333f228520dd6` |
  | `fasta/contaminants_2026_01.fasta` | `https://raw.githubusercontent.com/maxperutzlabs-ms/perutz-ms-contaminants/10ccd5489bf1167b644bed89e271d9731cf63219/contaminants_2026_01.fasta` | 184092 | `bfa25172681ea8960e3b67d5119cc0b1a464fe69074fb8d66b025a8fc5366a86` |

- Conventions of the owner's recent libraries (`D:/development/libraries/proteovault/pyproject.toml`): src layout, `uv_build` backend, `uv` for everything. The installed uv is 0.13.5. `uv init` inside an existing git repo writes no `.gitignore`, and it sets `requires-python` from the default interpreter, which is >=3.15 on this machine; proteovault uses >=3.12. Proteovault's `uv_build>=0.8.16,<0.9.0` range is outdated, so let `uv init` write that range.
- `uv_build` 0.13.5 puts all files under `src/pdc/` into the wheel by default, including JSON and subfolders (checked by the reviewer with `uv build --wheel`). The schemas and examples need no build configuration.
- Trap: this machine has `core.autocrlf=true` (global gitconfig). Git would check out the example JSON documents with CRLF on Windows, so their bytes would no longer match the hashes stored in the documents that point to them. A2 handles this.
- Trap: tests must never write to the real cache folder. All code that uses the cache must read the module constant when it runs (not bind it as a default argument or copy it with `from ... import`), so that an autouse fixture can monkeypatch it to `tmp_path`.
- Trap: in tests, build `file://` URLs with `Path.as_uri()`. Gluing `"file://"` to a Windows path gives a URL that `urllib` cannot open.

## Decided

- **Scope** (owner, 2026-12-07). Exactly `design/client-prototype.md`: a minimal showcase, kept as simple as possible.
- **Plan files** (owner, 2026-12-07). One phase plan, in `design/client-prototype-plan/` in this repo, not in the middle-management repo.
- **Local manifests** (owner, 2026-12-07). A `Dataset` from `load_manifest` has `collection = None`, and its files go to `<cache>/datasets/_local/<dataset>/<version>/`. Deliberately the simplest option; the final design is an open decision in the scope document. Plan nothing beyond it.
- **Cache folder** (owner, 2026-12-07). `platformdirs.user_cache_dir("pdc", appauthor=False)`; on Windows this is `C:\Users\<user>\AppData\Local\pdc\Cache`. Without `appauthor=False` it would be `...\pdc\pdc\Cache`. `platformdirs` is an approved dependency.
- **Document hashes** (owner, 2026-12-07). `resolve` checks the SHA-256 of each collection index and manifest against the entry that points to it.
- **`list_datasets()`** (owner, 2026-12-07). Returns identifier strings `collection/dataset@version`.
- **Real downloads** (owner, 2026-12-07). Sources are downloaded over HTTPS with stdlib `urllib`: streamed to `<cache>/tmp/`, hashed while writing, checked against the manifest, then renamed to the target path. No source store.
- **Documents stay local** (owner, 2026-12-07). The registry index, collection index and manifest ship in `src/pdc/examples/`. `read_document(url)` is a mock that loads them from that folder, with URLs relative to it; it is the only place that knows where documents come from.
- **Plain sources only** (owner, 2026-12-07). Zip support is dropped; the example data doesn't need it.
- **Document hashes are written by a script** (owner, 2026-12-07). `tools/update_hashes.py` writes the SHA-256 of the manifest into the collection index, and of the collection index into the registry index. It creates no data files. The examples folder is `-text` in `.gitattributes`.
- **Identifier pattern** (owner, 2026-12-07, during A1). Every `id` and `version` in the three schemas must match `^[A-Za-z0-9][A-Za-z0-9._-]*$`. They become folder names in the cache and parts of `collection/dataset@version`, so `..`, `/` and `@` are rejected by the schema; only source `path`s need the target path check of A3.
- **Library errors** (owner, 2026-12-07, during A1). The library may define its own error classes where they make errors clearer. Documents that are not JSON or don't match their schema raise `pdc.DocumentError` (a `ValueError`), which names the document (`source`), the failing field and the reason; the original error is chained.
- **Offline tests** (owner, 2026-12-07). Tests use a local manifest whose sources are temporary local files with `file://` URLs. Exactly one test, marked as needing the network and not run by default, downloads the real example dataset.

## Questions

None open.

## Steps

- [x] **A1** `feat(client): add package with document schemas and loaders`. Blocked by: nothing.
  - Done: in the commit with this summary (the plan update is amended into it), reviewed. Deviations, by owner decision during the step: identifiers get a schema pattern, and the loaders raise `DocumentError` instead of letting `jsonschema.ValidationError` propagate (both in Decided).
  - `client/` from `uv init --lib`: package `pdc`, `uv_build`, `requires-python >=3.12`, `.python-version` 3.12, `.gitignore` as in proteovault, `jsonschema` and dev `pytest`.
  - Schemas in `src/pdc/schemas/` (`registry-index.json`, `collection-index.json`, `manifest.json`): `schema` is the constant `"0.1"`, no extra fields allowed, `sha256` is 64 lowercase hex characters, plain sources only, no path rules.
  - `documents.py`: frozen dataclasses (`RegistryIndex`, `CollectionEntry`, `CollectionIndex`, `DatasetEntry`, `Manifest`, `Source`, `Dataset(manifest, collection)`; list fields are tuples), `parse_registry_index`, `parse_collection_index`, `parse_manifest` (each `(content: bytes | str, source: str)`), and `load_manifest(path)`. `pdc` exports `Dataset`, `DocumentError` and `load_manifest`; the index parsers have plain names in `documents.py` so A2 and A4 can import them, but are not exported.

- [ ] **A2** `feat(client): add example documents and read_document`. Blocked by: nothing.
  - Write the three example documents in `src/pdc/examples/` by hand, with the layout of the scope document: `registry.json`, `collections/tiny-raw.json`, `manifests/thermo-exploris480-dia-0.1.0.json`. The manifest lists the two files from the table in Facts.
  - `tools/update_hashes.py` writes the SHA-256 of the manifest into the collection index, then the SHA-256 of the updated collection index into the registry index, in that order. It hashes the bytes as written to disk. Write JSON with a fixed indent and `newline="\n"`, so a second run changes nothing.
  - Add a `.gitattributes` entry that marks the examples folder `-text` (the `core.autocrlf` trap in Facts).
  - `remote.py::read_document(url)` returns the bytes of a document from the examples folder, with `url` relative to it. Returning bytes lets A4 hash exactly what it parses.
  - Reuse: validate the documents with the A1 loaders in `update_hashes.py`. Run it with `uv run` from `client/`. The schema requires 64 lowercase hex characters for every `sha256`, so hand-written documents need a valid placeholder (for example 64 zeros), not `…`.
  - Tests: every example document loads through `read_document`; the `sha256` in the registry index and the collection index match the documents they point to.

- [ ] **A3** `feat(client): download and fetch dataset files`. Blocked by: nothing.
  - `remote.py::download(url, dest)` streams a URL with `urllib.request.urlopen` to `dest`, hashes while writing, and returns the SHA-256. It does not compare hashes; that happens in `fetch.py`, per the scope document.
  - `fetch.py`: the cache constant (see Decided; add `platformdirs`) and one error class for hash mismatches that names the file and the expected and actual hash.
  - `fetch_file(ds, path)`: if the file exists at its target path, return it. Otherwise download to a new file in `<cache>/tmp/`, compare the hash, then rename to the target path (`Path.replace`; `tmp/` and the dataset folder are on the same volume) or delete the temporary file and raise. An unknown `path` raises a clear error that names it.
  - `fetch_dataset(ds)` does this for every source and returns the dataset folder `<cache>/datasets/<collection>/<dataset>/<version>/`, with `_local` when `Dataset.collection` is `None`.
  - Target path check: compare resolved paths with `is_relative_to` on the dataset folder. A check on the string alone misses Windows drive paths such as `C:/x`.
  - Export `fetch_dataset`, `fetch_file` and the error class.
  - Tests, all offline (autouse fixture for the cache; a local manifest with `file://` sources in `tmp_path`): files land at their target paths with the right content; a second fetch does not download again; `fetch_file` fetches one file; a wrong hash raises the mismatch error and leaves no file in `tmp/` or at the target path; target paths with `..` or an absolute path are rejected; a local manifest goes under `_local`.

- [ ] **A4** `feat(client): resolve identifiers and list datasets through the registry`. Blocked by: nothing.
  - `resolve("collection/dataset@version")`: registry index, then collection index, then manifest, each through `read_document`; returns a `Dataset` with its collection set. The version is required; an identifier without one, or one the indexes don't list, raises a clear error that names the identifier.
  - Check the SHA-256 of the collection index and manifest bytes against the entry that points to it (see Decided), with the error class from A3.
  - Pass the document URL as `source` to the A1 parsers, so a `DocumentError` names the document.
  - `list_datasets()` returns all `collection/dataset@version` identifiers from the registry and collection indexes only, never the manifests. It reads collection indexes the same way as `resolve`, so their hashes are checked too.
  - Export `resolve` and `list_datasets`.
  - The one network test: `resolve("tiny-raw/thermo-exploris480-dia@0.1.0")`, then `fetch_dataset`, checks that both files exist. Mark it with a registered pytest marker (for example `network`) that is skipped by default and runs on request; check that the documented opt-in command really runs it.
  - Tests (offline): `resolve` returns the example dataset with collection `tiny-raw`; a missing version and an unknown identifier raise; a collection index or manifest whose bytes don't match the stored hash raises the mismatch error (for example by monkeypatching `read_document`); `list_datasets` returns `["tiny-raw/thermo-exploris480-dia@0.1.0"]`.

- [ ] **A5** `feat(client): add pdc CLI and usage docs`. Blocked by: nothing.
  - `cli.py` with argparse: `pdc list` prints one identifier per line; `pdc fetch ID [PATH]` resolves `ID`, then fetches the whole dataset, or only `PATH`, and prints the returned path. Register the `pdc` entry point in `pyproject.toml`.
  - A short usage section in `client/README.md`: the Python API (`resolve`, `fetch_dataset`, `fetch_file`, `load_manifest`), the two CLI commands, and how to run the network test.
  - Not in this step: friendly error output (see Not planned).
  - Tests (offline): `pdc list` output; `pdc fetch` with and without `PATH` prints a path that exists, with `resolve` or the download monkeypatched so no network is needed.

## Backlog

Nothing yet.
