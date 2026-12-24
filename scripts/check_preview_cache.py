"""Opt-in D2J parity and timing check. Run with python -m scripts.check_preview_cache."""
from __future__ import annotations

import math
import os
import tempfile
import time
from pathlib import Path


def signature(parts):
    for part in parts:
        bounds = part.bounding_box()
        yield (part.label, tuple(part.color) if part.color is not None else None,
               len(part.solids()), part.volume, *bounds.min, *bounds.max)


def compare(cold, warm):
    for i, (a, b) in enumerate(zip(cold, warm, strict=True)):
        if a[:3] != b[:3] or any(not math.isclose(x, y, rel_tol=1e-6, abs_tol=1e-6)
                                for x, y in zip(a[3:], b[3:], strict=True)):
            raise ValueError(f"geometry mismatch at {i}: {a} != {b}")


def main():
    from scripts.bake_c172p_installation_story import _engine_parts_cached
    from scripts.geometry_cache import enabled

    if not enabled() or os.environ.get("MEDIS_BREP_CACHE") == "0":
        raise SystemExit("Enable the geometry cache to test reuse")

    def measure(label, directory):
        start = time.monotonic()
        parts = _engine_parts_cached(directory)
        print(f"{label}: {len(parts)} parts in {time.monotonic() - start:.2f}s", flush=True)
        return list(signature(parts))

    with tempfile.TemporaryDirectory() as directory:
        cache = Path(directory)
        baseline = measure("uncached", None)
        compare(baseline, measure("populate", cache))
        compare(baseline, measure("warm", cache))
        # Model the cost of one missing group without editing the source tree.
        manifest, = (cache / "groups-v1").glob("*relieved_accessories/*/manifest.json")
        manifest.unlink()
        compare(baseline, measure("accessories miss", cache))


if __name__ == "__main__":
    main()
