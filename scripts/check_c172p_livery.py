#!/usr/bin/env python3
"""Check the C172P propeller and cowling paint and decal splits (`c172p_livery.py`).

For each finished part set: every piece is a valid solid with a unique label, the pieces of
each original solid fill its volume (within `VOLUME_TOL`), and no two pieces overlap (they may
only share faces). Usage: python scripts/check_c172p_livery.py <out.json>
"""

from __future__ import annotations

import json
import sys
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_livery as L  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_cowling import build_c172p_cowling  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_propeller import build_c172p_propeller  # noqa: E402
from scripts.cad_component_exports import interferences  # noqa: E402

VOLUME_TOL = 1e-5  # relative
VOLUME_EPS = 1e-7  # relative integration tolerance for the volumes compared
PROP_DEG = 30.0


def _volume(solid) -> float:
    """Volume integrated to VOLUME_EPS.

    `Solid.volume` uses OCCT's default integration, which on the trimmed spline cowl skin (nose-cap
    roll-off, joint groove, fastener pockets) is off by a few hundred mm3: more than VOLUME_TOL, and
    different for the whole skin and for its painted pieces even though they fill the same volume.
    """
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid.wrapped, props, VOLUME_EPS, False)
    return props.Mass()


def _check(name: str, original, finished) -> dict:
    labels = [p.label for p in finished]
    v0 = sum(_volume(p) for p in original)
    v1 = sum(_volume(p) for p in finished)
    painted = [p for p in finished if p.label not in {o.label for o in original} or p.label in (L.PROP_LABEL, L.UPPER_COWL, L.LOWER_COWL, L.OIL_DOOR)]
    res = interferences(list(combinations(painted, 2)))
    return {
        "pieces": len(finished),
        "new_pieces": sorted(set(labels) - {o.label for o in original}),
        "valid": all(p.is_valid for p in finished),
        "labels_unique": len(set(labels)) == len(labels),
        "volume_mm3": [round(v0, 1), round(v1, 1)],
        "volume_rel_error": abs(v1 - v0) / v0,
        "pairs_tested": res["pairs_tested"],
        "overlaps_mm3": res["overlaps_mm3"],
    }


def main(out: Path) -> int:
    prop = list(build_c172p_propeller(prop_deg=PROP_DEG).children)
    cowl = list(build_c172p_cowling().children)
    report = {
        "propeller": _check("propeller", prop, L.finished_propeller(prop, PROP_DEG)),
        "cowling": _check("cowling", cowl, L.finished_cowling(cowl)),
    }
    ok = all(
        r["valid"] and r["labels_unique"] and r["volume_rel_error"] < VOLUME_TOL and not r["overlaps_mm3"]
        for r in report.values()
    )
    report["status"] = "pass" if ok else "fail"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    from scripts.check_memo import run_memo

    with run_memo():  # @memo builders (cowl shell, inlet lips, ...) built once per run, as in a cad model build
        raise SystemExit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("build/c172p_livery.json")))
