"""Preview Lab library cards for engines added from the family template, used on their first bake (#330).

A standalone accessory gets its first card from `bake_accessory.registry_entry`; an engine built from the family
registry gets it from here. The bake fills in the files, metrics and clips; what a person wrote (name, status, scope,
disclaimer) is kept on every later bake. Standard library only.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.engine_preview import records  # noqa: E402
from families.lycoming_parallel_valve.variants import preview_engines  # noqa: E402  (standard library only)

FIRST_CARDS: dict[str, dict] = {
    v.preview["model_id"]: v.preview["card"] for v in preview_engines() if v.preview.get("card")
} | {r["model_id"]: r["card"] for r in records().values()}
