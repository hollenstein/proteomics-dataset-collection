"""Minimal prototype client for the Proteomics Dataset Collection."""

from pdc.documents import Dataset, DocumentError, load_manifest
from pdc.fetch import (
    HashMismatchError,
    fetch_dataset,
    fetch_file,
    list_datasets,
    resolve,
)

__all__ = [
    "Dataset",
    "DocumentError",
    "HashMismatchError",
    "fetch_dataset",
    "fetch_file",
    "list_datasets",
    "load_manifest",
    "resolve",
]
