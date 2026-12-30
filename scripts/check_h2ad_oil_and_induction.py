#!/usr/bin/env python3
"""Check the O-320-H2AD sump, carburettor, intake pipes, oil pump, filter, filler and breather (issue #450, slice 7).

    python scripts/check_h2ad_oil_and_induction.py [--json OUT.json] [--part solids|pump|installed|running ...]

- solids: every part is one valid solid, and there are as many of each as PC-122-H lists.
- pump: over one tooth pitch the two impellers neither cut each other nor the body, and turn against each other.
- installed: everything here against itself, the case with its studs, and the four cylinders.
- running: at eight crank angles, the crankshaft, rods, camshaft and pump gear against what stands in the case.

Not covered: the magneto, starter, alternator, drain tubes, baffles and engine mount, which are not modelled yet.
"""

from __future__ import annotations

import argparse
import gc
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import build123d as bd  # noqa: E402
import check_h2ad_crankcase as case_check  # noqa: E402
import check_h2ad_cranktrain as train  # noqa: E402
import check_h2ad_cylinders as cylinders  # noqa: E402
from core.part_motion import stated_motion  # noqa: E402
from core.shared_parts import sharing  # noqa: E402
from scripts.part_store import once  # noqa: E402
from scripts.proofs import measured  # noqa: E402
from engines.lycoming_o320_h2ad import interfaces as I  # noqa: E402
from engines.lycoming_o320_h2ad.subassemblies import cranktrain as CT  # noqa: E402
from engines.lycoming_o320_h2ad.subassemblies import cylinder as Y  # noqa: E402
from engines.lycoming_o320_h2ad.subassemblies import induction as N  # noqa: E402
from engines.lycoming_o320_h2ad.subassemblies import oil_system as O  # noqa: E402

# Units per engine in PC-122-H Figs. 5 and 12 to 17. Lock and plain washers are one ring each.
COUNTS = {
    "AN844_12D": 1,  # Fig. 5
    "70485": 4, "LW18101": 4, "LW15592_8_32": 4, "LW15592_8_28": 4, "73346": 4, "LW25_1_25": 8,  # Fig. 12
    "70457": 1, "75675": 1, "72220": 1, "LW14784": 1,  # Fig. 13
    "LW15071": 1, "LW14293": 1, "31C_15": 4, "LW25_5_63": 5, "LW25_0_94": 7, "LW25_2_56": 2, "STD551": 1, "61378": 1, "06E19769_": 1, "61358": 1,  # Fig. 14
    "LW15345": 1, "STD2057": 1, "STD1063": 1, "LW15262": 1, "LW15997": 1, "LW15022": 1, "LW15998": 1, "LW15070": 1, "51A21091": 1, "STD557": 1,
    "66145": 1, "06A19956": 1, "8313": 1, "60430": 1,  # Fig. 15
    "LW15046": 1, "LW16118": 1, "MS29512_08": 2, "LW25_3_00": 1, "54E23093": 2, "53E22144": 1, "60096": 1, "03D23350": 1, "LW38_0_75": 2,  # Fig. 16
    "STD1410": 8, "25C_12": 7, "STD1411": 7,
}
# The carburettor's small parts are drawn into its body, as on the D2J, whose shape this is. Not a fit to check here.
CARBURETOR_OWN = "10-5217_"
PRINT = "spin_on_canister_label"  # the filter's printed label: many small letters


def fixed() -> list:
    out = [N.build_sump(), N.build_carburetor(), *(N.build_intake_pipe(n) for n in I.CYLINDERS), O.build_pump_body(), O.build_filter(),
           O.build_filler(), O.build_breather(), O.build_fuel_pump_cover()]
    return [p for group in out for p in cylinders._loose(group)]


def turning(deg: float) -> list:
    return [p for group in (O.build_pump_shaft(deg), O.build_driven_impeller(deg)) for p in cylinders._loose(group)]


def check_solids(fails: list[str]) -> dict:
    counts = dict.fromkeys(COUNTS, 0)
    parts = fixed() + turning(0.0)
    for part in parts:
        if not part.is_valid or part.volume <= 0 or (len(part.solids()) != 1 and PRINT not in part.label):
            fails.append(f"{part.label}: valid {part.is_valid}, volume {part.volume:.1f}, solids {len(part.solids())}")
        for key in COUNTS:
            counts[key] += key in part.label
    for key, want in COUNTS.items():
        if counts[key] != want:
            fails.append(f"{key}: {counts[key]} modelled, {want} in the catalogue")
    return {"solids": len(parts), "parts": counts}


def _distance(a, b) -> float:
    return a.distance_to(b)


def check_pump(fails: list[str]) -> dict:
    body = [p for p in cylinders._boxed(cylinders._loose(O.build_pump_body()))]
    pitch = 360.0 / O.TEETH / abs(I.GEAR_TRAIN.speed("pump"))
    gaps = {}
    for k in range(6):
        deg = pitch * k / 6
        parts = cylinders._boxed(turning(deg))
        cylinders._compare(parts, body, fails, f"pump at {deg:.1f} deg")
        for a, b in itertools.combinations(parts, 2):
            cylinders._compare([a], [b], fails, f"pump at {deg:.1f} deg")
        one, two = (next(p for p, _ in parts if key in p.label) for key in ("LW15998", "LW15997"))
        gaps[f"{deg:.1f}"] = round(measured("h2ad-gap", _distance, one, two), 3)
        if gaps[f"{deg:.1f}"] > 0.5:
            fails.append(f"pump at {deg:.1f} deg: the impellers stand {gaps[f'{deg:.1f}']} mm apart")
    if I.GEAR_TRAIN.speed("pump") != -I.GEAR_TRAIN.speed("oil_impeller"):
        fails.append("the two impellers do not turn against each other at one speed")
    return {"impeller_gap_mm": gaps}


def check_installed(fails: list[str]) -> dict:
    parts = cylinders._boxed(p for p in fixed() + turning(I.REST_CRANK_DEG) if PRINT not in p.label)
    pairs = 0
    for a, b in itertools.combinations(parts, 2):
        if a[0].label.startswith(CARBURETOR_OWN) and b[0].label.startswith(CARBURETOR_OWN):
            continue
        pairs += cylinders._compare([a], [b], fails, "installed")
    pairs += cylinders._compare(parts, case_check.case(), fails, "case")
    for n in I.CYLINDERS:
        pairs += cylinders._compare(parts, cylinders._boxed(cylinders._loose(Y.build_cylinder(n))), fails, f"cylinder {n}")
    port_gap = {}
    for n in I.CYLINDERS:  # each pipe sits on its port's gasket
        pipe = next(p for p in cylinders._loose(N.build_intake_pipe(n)) if "70485" in p.label)
        gasket = next(p for p in cylinders._loose(Y.build_cylinder(n)) if "71973" in p.label)
        port_gap[n] = round(measured("h2ad-gap", _distance, pipe, gasket), 3)
        if port_gap[n] > 0.02:
            fails.append(f"intake pipe {n} is {port_gap[n]} mm from its gasket")
    return {"pairs_compared": pairs, "pipe_to_gasket_mm": port_gap}


def check_running(fails: list[str]) -> dict:
    still = cylinders._boxed(p for p in fixed() if PRINT not in p.label)
    gage, gage_box = next(q for q in still if "LW14784" in q[0].label)
    out = {}
    for deg in train.POSES:
        moving = cylinders._boxed(q for group in (CT.build_crankshaft(deg), CT.build_camshaft(deg), CT.build_pump_gear(deg),
                                                  *(CT.build_piston_rod(n, deg) for n in I.CYLINDERS)) for q in train._solids(group))
        pump = cylinders._boxed(turning(deg))
        pairs = cylinders._compare(moving, still, fails, f"{deg:g} deg") + cylinders._compare(pump, moving, fails, f"{deg:g} deg")
        pairs += cylinders._compare(pump, case_check.case(), fails, f"{deg:g} deg")
        near = [q for q, box in moving if train._near(box, gage_box, 10.0)]
        out[f"{deg:g}"] = {"pairs": pairs, "gage_clearance_mm": round(min((measured("h2ad-gap", _distance, gage, q) for q in near), default=10.0), 2)}
        if not all(stated_motion(p) for p, _ in pump):
            fails.append("a part of the pump's shafts states no motion")
        del moving, pump, near
        gc.collect()
        print(f"  {deg:g} deg done, {len(fails)} failure(s) so far, peak memory {cylinders._peak_gb():.1f} GB", flush=True)
    return out


PARTS = {"solids": check_solids, "pump": check_pump, "installed": check_installed, "running": check_running}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--part", choices=PARTS, action="append", help="only these; default all")
    args = parser.parse_args()
    fails: list[str] = []
    report: dict = {}
    with sharing(once):
        for name in args.part or PARTS:
            report[name] = PARTS[name](fails)
            gc.collect()
            print(f"{name}: {json.dumps(report[name])[:400]}; {len(fails)} failure(s) so far", flush=True)
    report["failures"] = fails
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    for f in fails:
        print("FAIL", f)
    print(f"{'FAILED' if fails else 'passed'}: {', '.join(args.part or PARTS)}; {len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
