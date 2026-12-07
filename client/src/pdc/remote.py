"""Access to documents and data files.

``read_document`` is a mock for hosted documents: it reads the documents
that ship with the package in ``pdc/examples/``. It is the only place in the
library that knows where documents come from. ``download`` fetches data files
for real with ``urllib``.
"""

import hashlib
import urllib.request
from importlib.resources import files
from pathlib import Path

CHUNK_SIZE = 1024 * 1024


def read_document(url: str) -> bytes:
    """Return the bytes of a document; ``url`` is relative to the examples folder."""
    return files("pdc").joinpath("examples", url).read_bytes()


def download(url: str, dest: Path) -> str:
    """Stream ``url`` to the file ``dest`` and return the SHA-256 of its bytes."""
    sha256 = hashlib.sha256()
    with urllib.request.urlopen(url) as response, open(dest, "wb") as file:
        while chunk := response.read(CHUNK_SIZE):
            sha256.update(chunk)
            file.write(chunk)
    return sha256.hexdigest()
