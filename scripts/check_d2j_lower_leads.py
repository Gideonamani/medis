"""Check that the O-320-D2J's four lower ignition leads clear the crankcase, the accessory housing and the C172P
engine mount with its J-9613-49 isolators.

The lower leads cross behind the magnetos and run under the case past the lower dynafocal ears, between the
crankcase's rear flange, the rear baffles and the isolator stacks. Until 2026-12-14 the cylinder 2 lead cut the
crankcase's rear flange and the cylinder 3 lead the lower right isolator plate; nothing in CI looked at those pairs.
This builds only the parts involved, so it is quick.

It also measures that the foot of each lower lead clamp touches the part it is screwed to. The assembly audit asks that
too, but of sample points about 3 mm apart on a casting, so it cannot tell a seated foot from one that floats 2 mm (#155).

    python scripts/check_d2j_lower_leads.py [--json OUT]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build123d as bd  # noqa: E402

from engines.lycoming_o320_d2j import harness_routes as HR  # noqa: E402
from engines.lycoming_o320_d2j import harness_stations as HS  # noqa: E402
from engines.lycoming_o320_d2j.subassemblies import accessories_and_plumbing as A  # noqa: E402
from engines.lycoming_o320_d2j.subassemblies import accessory_housing, crankcase  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_engine_mount import build_c172p_engine_mount  # noqa: E402
from powerplants.geometry import sweep  # noqa: E402

MIN_GAP = 1.0  # mm between a lower lead's surface and any of these parts
OVERLAP = 0.01  # mm^3
FOOT_GAP = 0.05  # mm between a clamp's stay and the part it stands on


def _solids(obj) -> list[bd.Solid]:
    if isinstance(obj, bd.Solid):
        return [obj]
    out = []
    for child in getattr(obj, "children", ()) or ():
        out += _solids(child)
    if not out and hasattr(obj, "solids"):
        out = [s for s in obj.solids()]
    return out


def _near(a: bd.Shape, b: bd.Shape, margin: float = 10.0) -> bool:
    x, y = a.bounding_box(), b.bounding_box()
    return not (x.min.X > y.max.X + margin or y.min.X > x.max.X + margin or x.min.Y > y.max.Y + margin
                or y.min.Y > x.max.Y + margin or x.min.Z > y.max.Z + margin or y.min.Z > x.max.Z + margin)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path)
    args = ap.parse_args(argv)

    leads = [sweep(f"Harness_lead_cyl_{n}_lower", path, HR.LEAD_OD, 0.0, "#202020")
             for n, upper, path in A.harness_lead_routes() if not upper]
    castings = [crankcase.build_crankcase_half(-1), crankcase.build_crankcase_half(1),
                *_solids(accessory_housing.accessory_housing_components()[0])]
    obstacles = [*castings, *_solids(build_c172p_engine_mount(include_isolators=True))]
    rows, failures = [], []
    for lead in leads:
        for part in obstacles:
            if not _near(lead, part):
                continue
            label = part.label or "unlabelled"
            common = lead & part
            volume = sum(s.volume for s in common.solids()) if common is not None else 0.0
            gap = 0.0 if volume > OVERLAP else lead.distance_to(part)
            rows.append({"lead": lead.label, "part": label, "overlap_mm3": round(volume, 3), "gap_mm": round(gap, 2)})
            if volume > OVERLAP or gap < MIN_GAP:
                failures.append(rows[-1])
    feet = []
    for station in (HS.rear_crossover_clamp(), HS.rail_clamp("R"), HS.rail_clamp("L")):
        stay = next(p for p in A.harness_clamp(station) if p.label.endswith("_clamp_stay"))
        gap, part = min(((stay.distance_to(p), p.label) for p in castings), key=lambda x: x[0])
        feet.append({"stay": stay.label, "part": part, "gap_mm": round(gap, 3)})
        print(f"  {stay.label:45s} stands on {part:40s} gap {gap:.3f} mm")
    for r in sorted(rows, key=lambda r: r["gap_mm"])[:12]:
        print(f"  {r['lead']:28s} {r['part']:60s} gap {r['gap_mm']:6.2f} mm  overlap {r['overlap_mm3']} mm3")
    loose = [f for f in feet if f["gap_mm"] > FOOT_GAP]
    for f in loose:
        print(f"FAIL {f['stay']} stands {f['gap_mm']} mm off {f['part']}")
    for f in failures:
        print(f"FAIL {f['lead']} <-> {f['part']}: overlap {f['overlap_mm3']} mm3, gap {f['gap_mm']} mm")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps({"min_gap_mm": MIN_GAP, "pairs": rows, "clamp_feet": feet, "failures": failures + loose}, indent=2))
    bad = len(failures) + len(loose)
    print("PASS" if not bad else f"FAIL: {bad} pair(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
