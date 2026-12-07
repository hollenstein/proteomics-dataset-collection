"""Access to documents and data files.

``read_document`` is a mock for hosted documents: it reads the documents
that ship with the package in ``pdc/examples/``. It is the only place in the
library that knows where documents come from.
"""

from importlib.resources import files


def read_document(url: str) -> bytes:
    """Return the bytes of a document; ``url`` is relative to the examples folder."""
    return files("pdc").joinpath("examples", url).read_bytes()
