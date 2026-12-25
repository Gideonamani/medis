"""The Preview Lab record of an engine that is not in the parallel-valve registry: its own `engines/<id>/preview.json`.

Engines of `families/lycoming_parallel_valve/variants.py` are read there. This list is for engines of other families,
which build themselves from their own `assemblies/standalone_engine.py`. Standard library only.
"""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OTHER_ENGINES = ("lycoming_o320_h2ad",)  # Lycoming 76 series, issue #450


@cache
def record(engine_id: str) -> dict:
    return json.loads((ROOT / "engines" / engine_id / "preview.json").read_text(encoding="utf-8"))


def records() -> dict[str, dict]:
    """Engine id -> its record."""
    return {engine_id: record(engine_id) for engine_id in OTHER_ENGINES}
