import pytest

import pdc.fetch


@pytest.fixture(autouse=True)
def cache_dir(tmp_path, monkeypatch):
    """Point the cache to a temporary folder, so tests never touch the real one."""
    cache = tmp_path / "cache"
    monkeypatch.setattr(pdc.fetch, "CACHE_DIR", cache)
    return cache
