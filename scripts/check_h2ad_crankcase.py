#!/usr/bin/env python3
"""Check the O-320-H2AD crankcase against its drawing and against what turns inside it (issue #450, slice 5).

    python scripts/check_h2ad_crankcase.py [--json OUT.json] [--part solids|sump_joint|fixed|moving ...]

- solids: every part is one valid solid, the halves meet at Y = 0, and their extents are PC-122-H Fig. 6's.
- sump_joint: nothing opens past the sump gasket, where oil would run out.
- fixed: halves, bearings, seal, studs and bolts do not cut each other. A bearing may fill its bore, not enter its wall.
- moving: at eight crank angles nothing that turns or slides touches the case or cuts its bearings.

Not covered: the cylinders, lifters, sump and accessories, which are not modelled yet, and the engine mount feet, which no
source places.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import multiprocessing
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import build123d as bd  # noqa: E402
import check_h2ad_cranktrain as train  # noqa: E402
from core.shared_parts import sharing  # noqa: E402
from scripts.part_store import once  # noqa: E402
from scripts.geometry_cache import enabled  # noqa: E402
from scripts.proofs import box_of, measured  # noqa: E402
from engines.lycoming_o320_h2ad import interfaces as I  # noqa: E402
from engines.lycoming_o320_h2ad.spec import S  # noqa: E402
from engines.lycoming_o320_h2ad.subassemblies import crankcase as CC  # noqa: E402
from families.lycoming_76_series.sump import joint_face  # noqa: E402

VOLUME_TOL = 0.5  # mm3
SUMP_BAND = 5.0  # mm inside the sump joint's edge that must be solid
NEAR = 3.0  # mm: distances above this are not reported
_case: list = []


def case() -> list:
    if not _case:
        _case.extend((p, box_of(p)) for p in train._solids(CC.build_crankcase()))
    return _case


def _overlap(a, b) -> float:
    """No distance test first: against a case half that is up to sixty times slower than the overlap itself."""
    common = a & b
    return 0.0 if common is None else sum(s.volume for s in common.solids())


def parting_face(part, side: int) -> float:
    """How far the half reaches from the parting plane, at most 0.01 mm past it. A bounding box is loose round a spline radius that ends there."""
    beyond = bd.Solid.make_box(700, 50, 500, bd.Plane((-650, 0.01 if side < 0 else -50.01, -250)))
    crossing = [f for f in part.faces() if (f.bounding_box().max.Y if side < 0 else -f.bounding_box().min.Y) > 0.005]
    if any(f.distance_to(beyond) <= 1e-7 for f in crossing):
        return float("inf")
    return min(side * p.Y for p in part.vertices())


def check_solids(fails: list[str]) -> dict:
    out = {}
    for part, box in case():
        if not part.is_valid or part.volume <= 0 or len(part.solids()) != 1:
            fails.append(f"{part.label}: valid {part.is_valid}, volume {part.volume:.1f}, solids {len(part.solids())}")
        out[part.label] = {"volume_mm3": round(part.volume, 1), "min": [round(v, 2) for v in box.min], "max": [round(v, 2) for v in box.max]}
    deck, parts = S.crankcase_deck_half_width, {part.label: part for part, _ in case()}
    for side, label in CC.HALF_LABELS.items():
        box = out[label]
        outer = max((box["min"][1], box["max"][1]), key=abs)
        for what, got, want, tol in (("parting face", parting_face(parts[label], side), 0.0, 0.01), ("top", box["max"][2], S.crankcase_rear_top_z, 0.15),
                                     ("sump face", box["min"][2], S.sump_flange_z, 0.05), ("nose", box["max"][0], 0.0, 0.01),
                                     ("rear pads", box["min"][0], I.X_CRANKCASE_REAR - 6.0, 0.05)):
            if abs(got - want) > tol:
                fails.append(f"{label} {what}: {got}, wanted {want}")
        if side * outer < deck - 0.01:
            fails.append(f"{label}: cylinder pads at {outer}, wanted {side * deck}")
    return out


def check_sump_joint(fails: list[str]) -> dict:
    """Oil stays in: a band inside the edge of the sump joint, and the lobe beyond it, are solid but for their screw and blind
    holes. The rear chamber's opening once ran 7 cm2 past the gasket at the right rear."""
    z = S.sump_flange_z
    face = joint_face(I.SUMP_OUTLINE_XY, z + 10.0)
    inner = bd.offset(face, -SUMP_BAND, kind=bd.Kind.INTERSECTION)
    lobe = bd.make_face(bd.Polyline(*[(x, y, z + 10.0) for x, y in I.SUMP_LOBE_XY], close=True))
    lobe = bd.fillet([p for p in lobe.vertices() if p.Y < -110.0 and p.X < -570.0], 17.0) - face
    holes = [bd.Pos(x, y, z + 10.0) * bd.Circle(d / 2 + 0.05) for x, y, d in (*((x, y, 6.35) for x, y in I.SUMP_BOLTS_XY), (*I.SUMP_OIL_HOLE_XY, 14.5))]
    out = {}
    for name, region in (("band", face - inner), ("lobe", lobe)):
        slab = bd.extrude(region - holes, amount=0.5, dir=(0, 0, 1))
        open_area = (slab.volume - sum(_overlap(slab, part) for part, _ in case() if part.label in CC.HALF_LABELS.values())) / 0.5
        out[name] = {"area_mm2": round(slab.volume / 0.5, 1), "open_mm2": round(open_area, 2)}
        if open_area > 1.0:
            fails.append(f"sump joint {name}: {open_area:.0f} mm2 open")
    return out


def check_fixed(fails: list[str]) -> dict:
    pairs = 0
    for (a, box_a), (b, box_b) in itertools.combinations(case(), 2):
        if train._near(box_a, box_b, 0.0):
            pairs += 1
            volume = measured("h2ad-overlap", _overlap, a, b)
            if volume > VOLUME_TOL:
                fails.append(f"{a.label} / {b.label}: overlap {volume:.1f} mm3")
    return {"pairs_compared": pairs}


def _around(fixed, box) -> bd.Shape | None:
    """What a case half has within `NEAR` of a box: measuring a rod against the whole half takes seconds."""
    size = [b - a + 2 * NEAR for a, b in zip(box.min, box.max)]
    common = fixed & bd.Solid.make_box(*size).moved(bd.Location(tuple(a - NEAR for a in box.min)))
    return bd.Compound(list(common.solids())) if common is not None and common.solids() else None


def overlap_near(small, big) -> float:
    """The volume two parts share, measured on what a part with many faces has near the other."""
    if len(big.faces()) > 200:
        big = _around(big, small.bounding_box())
    return 0.0 if big is None else _overlap(small, big)


def _gap(part, fixed) -> list:
    """How near a moving part comes to a fixed one (None: not within `NEAR`), and the volume they share if they touch."""
    around = _around(fixed, part.bounding_box()) if fixed.label in CC.HALF_LABELS.values() else fixed
    gap = None if around is None else part.distance_to(around)
    return [gap, _overlap(part, around) if gap is not None and gap <= 1e-6 else 0.0]


def _pose(deg: float) -> tuple[list[str], dict[str, float]]:
    fails, nearest = [], {}
    for group, parts in train._groups(deg).items():
        for part in parts:
            box = box_of(part)
            for fixed, fixed_box in case():
                if not train._near(box, fixed_box, NEAR):
                    continue
                gap, volume = measured("h2ad-gap", _gap, part, fixed)
                if gap is None or gap > NEAR:
                    continue
                key = f"{group}-{'case' if fixed.label in CC.HALF_LABELS.values() else 'bearings, seal and studs'}"
                nearest[key] = round(min(gap, nearest.get(key, math.inf)), 3)
                if gap <= 1e-6 and fixed.label in CC.HALF_LABELS.values():
                    fails.append(f"{deg:g} deg: {part.label} touches {fixed.label}")
                if volume > VOLUME_TOL:
                    fails.append(f"{deg:g} deg: {part.label} / {fixed.label}: overlap {volume:.1f} mm3")
    return fails, dict(sorted(nearest.items()))


def _posed(deg: float) -> tuple[list[str], dict[str, float]]:
    with sharing(once):
        return _pose(deg)


def check_moving(fails: list[str]) -> dict:
    """The crank angles are independent, so each worker takes some. It loads the case the geometry cache just stored."""
    case()
    out = {}
    # spawn: a process forked after the CAD kernel started its threads hangs. Without the cache each would build the case.
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1) if enabled() else 1, mp_context=multiprocessing.get_context("spawn")) as pool:
        for deg, (found, nearest) in zip(train.POSES, pool.map(_posed, train.POSES)):
            fails += found
            out[f"{deg:g}"] = nearest
            print(f"  {deg:g} deg: {len(found)} failure(s)", flush=True)
    return out


PARTS = {"solids": check_solids, "sump_joint": check_sump_joint, "fixed": check_fixed, "moving": check_moving}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--part", choices=PARTS, action="append", help="only these; default all")
    args = parser.parse_args()
    fails: list[str] = []
    with sharing(once):
        report: dict = {name: PARTS[name](fails) for name in args.part or PARTS}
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
