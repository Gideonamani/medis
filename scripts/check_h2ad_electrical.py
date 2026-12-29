#!/usr/bin/env python3
"""Check the O-320-H2AD magneto, starter, alternator, leads, drain tubes and baffles (issue #450, slice 8).

    python scripts/check_h2ad_electrical.py [--json OUT.json] [--part solids|mesh|installed|running ...]

- solids: every part is one valid solid, and there are as many of each as PC-122-H lists.
- mesh: the magneto gear against the crank gear over a tooth pitch, and the starter's pinion pushed into the ring gear.
- installed: everything here against itself, the case with its studs, the four cylinders, the sump and the oil system.
- running: at eight crank angles, the crank train, ring gear and magneto drive against what stands still.

Not covered: the engine mount, exhaust and baffling, which belong to the airframe.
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

import check_h2ad_crankcase as case_check  # noqa: E402
import check_h2ad_cranktrain as train  # noqa: E402
import check_h2ad_cylinders as cylinders  # noqa: E402
import check_h2ad_oil_and_induction as oil  # noqa: E402
from accessories.kelly_erz_8011 import geometry as starter  # noqa: E402
from core.part_motion import stated_motion  # noqa: E402
from core.part_roles import stated_role  # noqa: E402
from core.shared_parts import sharing  # noqa: E402
from scripts.part_store import once  # noqa: E402
from scripts.proofs import measured  # noqa: E402
from engines.lycoming_o320_h2ad import interfaces as I  # noqa: E402
from engines.lycoming_o320_h2ad.subassemblies import cranktrain as CT  # noqa: E402
from engines.lycoming_o320_h2ad.subassemblies import cylinder as Y  # noqa: E402
from engines.lycoming_o320_h2ad.subassemblies import drains_and_baffles as D  # noqa: E402
from engines.lycoming_o320_h2ad.subassemblies import electrical as E  # noqa: E402

# Units per engine in PC-122-H Figs. 1, 4, 11, 18 and 19. A nut's or bolt's washers are one ring.
COUNTS = {
    "07A21516": 1, "LW31H0_88": 4, "LW15351": 1, "76908": 1,  # Fig. 1
    "76628": 1, "72566": 1,  # Fig. 4
    "LW15359": 4, "LW15358": 4, "LW15592_8_08": 8, "LW15361": 1, "LW15362": 1, "LW14680": 2, "72569": 2, "71611": 2, "71610": 2,  # Fig. 11
    "LW15659": 1, "LW15097": 1, "LW12681": 1, "66M19385": 2, "RHM38E": 16, "ignition_lead_nut": 8, "LW15045": 1,  # Fig. 18: a plug is a shell and a terminal
    "LW31_1_16": 1, "starter_nut": 3,  # Fig. 19
}
# Built as one unit elsewhere: their own inner fits (windings in a casting, a plug's terminal) are not this check's.
UNITS = ("alternator_", "RHM38E")
MOUNT = ("bracket", "strut", "link", "adjusting", "belt", "pivot")


def _unit(label: str) -> str | None:
    if label.startswith("alternator_") and any(k in label for k in MOUNT) and "v_belt" not in label:
        return None
    return next((u for u in UNITS if label.startswith(u)), None)


def fixed() -> list:
    groups = [E.build_magneto(), E.build_tachometer_adapter(), E.build_starter(), E.build_alternator(), E.build_spark_plugs(), E.build_leads(),
              *(D.build_drain_tube(n) for n in I.CYLINDERS), D.build_baffles()]
    return [p for group in groups for p in cylinders._loose(group)]


def turning(deg: float) -> list:
    return [p for group in (E.build_magneto_drive(deg), E.build_starter_ring(deg)) for p in cylinders._loose(group)]


def check_solids(fails: list[str]) -> dict:
    counts = dict.fromkeys(COUNTS, 0)
    parts = fixed() + turning(0.0)
    for part in parts:
        if not part.is_valid or part.volume <= 0 or len(part.solids()) != 1:
            fails.append(f"{part.label}: valid {part.is_valid}, volume {part.volume:.1f}, solids {len(part.solids())}")
        if stated_role(part) is None:
            fails.append(f"{part.label}: no role")
        for key in COUNTS:
            counts[key] += key in part.label
    for key, want in COUNTS.items():
        if counts[key] != want:
            fails.append(f"{key}: {counts[key]} modelled, {want} in the catalogue")
    labels = [p.label for p in parts]
    fails += [f"label used twice: {n}" for n in sorted({n for n in labels if labels.count(n) > 1})]
    return {"solids": len(parts), "parts": counts}


def _distance(a, b) -> float:
    return a.distance_to(b)


def check_mesh(fails: list[str]) -> dict:
    out, pitch = {}, 360.0 / I.GEAR_TRAIN["crank"].teeth
    for k in range(6):
        deg = pitch * k / 6
        crank = [p for p in train._solids(CT.build_crankshaft(deg)) if "gear" in p.label]
        gear = [p for p in cylinders._loose(E.build_magneto_drive(deg))]
        cylinders._compare(cylinders._boxed(crank), cylinders._boxed(gear), fails, f"magneto gear at {deg:.1f} deg")
        a, b = (next(p for p in group if key in p.label) for group, key in ((crank, "LW15949"), (gear, "LW15659")))
        out[f"{deg:.1f}"] = round(measured("h2ad-gap", _distance, a, b), 3)
        if out[f"{deg:.1f}"] > 0.4:
            fails.append(f"magneto gear at {deg:.1f} deg: {out[f'{deg:.1f}']} mm from the crank gear")
    # The pinion's angle is free, so its teeth are not compared: the shafts must stand at their working distance and the faces must meet.
    pinion = next(p for p in cylinders._loose(E.build_starter(starter.PINION_TRAVEL)) if "pinion" in p.label).bounding_box()
    ring = next(p for p in cylinders._loose(E.build_starter_ring()) if "72566" in p.label).bounding_box()
    y, z = (pinion.min.Y + pinion.max.Y) / 2, (pinion.min.Z + pinion.max.Z) / 2
    miss = (y * y + z * z) ** 0.5 - starter.MESH
    overlap = min(pinion.max.X, ring.max.X) - max(pinion.min.X, ring.min.X)
    if abs(miss) > 0.3 or overlap < 8.0:  # it slides 11.5 mm, from a little behind the ring
        fails.append(f"starter pinion: {miss:.2f} mm off its pitch distance, {overlap:.1f} mm of face in mesh")
    return {"magneto_gear_gap_mm": out, "pinion_off_pitch_mm": round(miss, 3), "pinion_face_in_mesh_mm": round(overlap, 1)}


def check_installed(fails: list[str]) -> dict:
    parts = cylinders._boxed(fixed() + turning(I.REST_CRANK_DEG))
    pairs = 0
    for a, b in itertools.combinations(parts, 2):
        if _unit(a[0].label) and _unit(a[0].label) == _unit(b[0].label):
            continue
        pairs += cylinders._compare([a], [b], fails, "installed")
    pairs += cylinders._compare(parts, case_check.case(), fails, "case")
    print(f"  against the case done, {len(fails)} failure(s) so far", flush=True)
    others = cylinders._boxed(p for p in oil.fixed() + oil.turning(I.REST_CRANK_DEG) if oil.PRINT not in p.label)
    pairs += cylinders._compare(parts, others, fails, "sump and oil system")
    for n in I.CYLINDERS:
        pairs += cylinders._compare(parts, cylinders._boxed(cylinders._loose(Y.build_cylinder(n))), fails, f"cylinder {n}")
    return {"pairs_compared": pairs}


def check_running(fails: list[str]) -> dict:
    still = cylinders._boxed(fixed())
    out = {}
    for deg in train.POSES:
        mine = cylinders._boxed(turning(deg))
        crank = cylinders._boxed(q for group in (CT.build_crankshaft(deg), CT.build_camshaft(deg), CT.build_pump_gear(deg),
                                                *(CT.build_piston_rod(n, deg) for n in I.CYLINDERS)) for q in train._solids(group))
        pairs = cylinders._compare(mine, still, fails, f"{deg:g} deg") + cylinders._compare(crank, still, fails, f"{deg:g} deg")
        pairs += cylinders._compare(mine, crank, fails, f"{deg:g} deg") + cylinders._compare(mine, case_check.case(), fails, f"{deg:g} deg")
        out[f"{deg:g}"] = pairs
        if not all(stated_motion(p) for p, _ in mine):
            fails.append("a part of the ring gear or magneto drive states no motion")
        del mine, crank
        gc.collect()
        print(f"  {deg:g} deg done, {len(fails)} failure(s) so far, peak memory {cylinders._peak_gb():.1f} GB", flush=True)
    return {"pairs_compared": out}


PARTS = {"solids": check_solids, "mesh": check_mesh, "installed": check_installed, "running": check_running}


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
            print(f"{name}: {json.dumps(report[name])[:600]}; {len(fails)} failure(s) so far", flush=True)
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
