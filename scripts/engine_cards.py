"""Preview Lab library cards of the engines and the aircraft, used on their first bake (#330).

A standalone accessory gets its first card from `bake_accessory.registry_entry`; an engine gets it from
its registry entry and an aircraft's powerplant from a `card.json` in its folder (`card-archer3.json` beside it for a second aircraft on the same engine), through here. The bake
fills in the files, metrics and clips; what a person wrote (name, status, scope, disclaimer) is kept on every later bake. Standard library only.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.engine_registry import ENGINES  # noqa: E402

FIRST_CARDS: dict[str, dict] = {e.model_id: e.record["card"] for e in ENGINES.values() if e.record.get("card")}
FIRST_CARDS |= {card["id"]: card for path in sorted((ROOT / "powerplants").glob("*/card*.json"))
                for card in [json.loads(path.read_text(encoding="utf-8"))]}
