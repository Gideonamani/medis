"""`shared` parts for a check: built once in a run, and kept between runs by the geometry cache.

    with sharing(once):
        ...

The cache keys each part on everything it is made from (`geometry_cache.shared_part`), so only a part that changed is
built again.
"""

from __future__ import annotations

from scripts.geometry_cache import cache_dir, enabled, shared_part

_built: dict = {}


def once(build, *values) -> list:
    """The parts of `build(*values)`. Every call returns the same objects: place them (`core.leaves`), do not change them."""
    key = (build, values)
    if key not in _built:
        _built[key] = shared_part(cache_dir() / "shared", build, values)[0] if enabled() else build(*values)
    return list(_built[key])
