# pdc

Minimal prototype client for the Proteomics Dataset Collection. See `design/client-prototype.md` in the repository root.

## Usage

Datasets are identified as `collection/dataset@version`; the version is required. Files are downloaded into the user cache folder (on Windows `C:\Users\<user>\AppData\Local\pdc\Cache`), under `datasets/<collection>/<dataset>/<version>/`. Files that are already there are not downloaded or checked again.

### Python

```python
from pdc import fetch_dataset, fetch_file, list_datasets, load_manifest, resolve

list_datasets()  # ['tiny-raw/thermo-exploris480-dia@0.1.0']

ds = resolve("tiny-raw/thermo-exploris480-dia@0.1.0")
folder = fetch_dataset(ds)  # downloads all files, returns the dataset folder
raw = fetch_file(ds, "raw/exploris480_ms1_dia_3cycles.raw")  # one file, returns its path

local = load_manifest("my-manifest.json")  # a manifest outside the registry
fetch_dataset(local)  # files go to datasets/_local/<dataset>/<version>/
```

Each downloaded file is checked against the SHA-256 hash in the manifest; on a mismatch, the file is deleted and `HashMismatchError` is raised.

### Command line

Run these from the `client/` folder:

```
uv run pdc list
uv run pdc fetch tiny-raw/thermo-exploris480-dia@0.1.0
uv run pdc fetch tiny-raw/thermo-exploris480-dia@0.1.0 raw/exploris480_ms1_dia_3cycles.raw
```

`pdc list` prints one identifier per line. `pdc fetch` downloads the whole dataset, or only the given file, and prints the path of the dataset folder or the file. A walkthrough with saved outputs is in [`notebooks/cli_tutorial.ipynb`](notebooks/cli_tutorial.ipynb).

## Tests

From the `client/` folder:

```
uv run pytest
```

The tests don't need the network. One test downloads the real example dataset; it is deselected by default. Run it with `uv run pytest -m network`. Selecting it by node ID alone is not enough, because the default options add `-m 'not network'`.
