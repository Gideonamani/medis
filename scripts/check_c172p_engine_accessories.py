"""Check the C172P vacuum pump stack and tachometer cable against the housing ports and the installed powerplant.

    python scripts/check_c172p_engine_accessories.py [--out DIR]

It fails when:

* a part is not one valid solid;
* the 61098 adapter does not seat on the housing's `vacuum_pad` port, or the 211CC pump on the adapter's `pump_pad`
  (origins one gasket apart, faces opposed, stud holes within 0.05 mm);
* the tach cable nut does not sit on the `tach_drive` port, or the cable misses the NAS557-4A grommet bore;
* any accessory solid overlaps any other installed solid, or comes closer than MIN_CLEARANCE_MM to one it should not
  touch (the gasket on the housing pad and the cable in its grommet are the expected contacts).

Writes a JSON report with the nearest neighbour of each main part.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import build123d as bd  # noqa: E402

from core.ports import check_mate  # noqa: E402
from engines.lycoming_o320_d2j import ports as D2J_P  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_engine_accessories as ACC  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_firewall import FIREWALL_FWD_X  # noqa: E402
from scripts.cad_component_exports import validate_parts  # noqa: E402

MIN_CLEARANCE_MM = 3.0
SCREEN_MM = 40.0
# Contacts by design: (accessory label prefix, installed label fragment).
EXPECTED_CONTACTS = (
    ("61183_", "21A21533-05_Accessory_housing_casting"),
    ("61098_", "21A21533-05_Accessory_housing_casting"),  # seated through the 61183 gasket
    ("Tachometer_Cable_Housing_Nut", "21A21533-05_Accessory_housing_casting"),
    ("C172P_Tachometer_Drive_Cable", "NAS557-4A_Tachometer_Grommet"),
    ("C172P_Tachometer_Drive_Cable", "0553006-207_Firewall_Bulkhead_Sheet"),
)
MAIN_PARTS = ("211CC_Dry_air_pump_body", "211CC_End_cover", "211CC_Inlet_nipple", "211CC_Outlet_nipple",
              "61098_Vacuum_pump_drive_adapter", "C172P_Tachometer_Drive_Cable", "Tachometer_Cable_Housing_Nut")


def _near(a: bd.BoundBox, b: bd.BoundBox, margin: float) -> bool:
    return all(lo - margin <= top and bottom - margin <= hi
               for lo, hi, bottom, top in zip(a.min, a.max, b.min, b.max))


def _expected(acc: str, other: str) -> bool:
    return any(acc.startswith(a) and b in other for a, b in EXPECTED_CONTACTS)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("/tmp/c172p_engine_accessories"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    pump_parts, frames = ACC.vacuum_pump_parts()
    cable_parts = ACC.tach_cable_parts()
    accessories = [*pump_parts, *cable_parts]
    validate_parts(accessories)
    problems: list[str] = []

    housing = D2J_P.installed_housing()
    pad = housing.port("vacuum_pad")
    seat = check_mate(pad, frames["adapter"].port("housing_face"))
    pump_seat = check_mate(frames["pump_pad"], frames["pump"].port("mount"))
    for name, rep in (("adapter on vacuum_pad", seat), ("pump on adapter", pump_seat)):
        if not (abs(rep.offset_mm - 0.8) < 0.05 and rep.normal_error_deg < 0.1 and rep.hole_count_matches
                and rep.worst_hole_mm is not None and rep.worst_hole_mm < 0.05):
            problems.append(f"{name}: {rep}")

    tach = housing.port("tach_drive")
    nut = next(p for p in cable_parts if p.label == "Tachometer_Cable_Housing_Nut")
    nbb = nut.bounding_box()
    if abs(nbb.max.X - tach.frame.origin[0]) > 0.05 or abs(nbb.center().Z - tach.frame.origin[2]) > 0.05:
        problems.append(f"tach nut not on tach_drive port: nut {nbb.max.X:.2f}/{nbb.center().Z:.2f}, "
                        f"port {tach.frame.origin}")
    end = ACC.tach_cable_points()[-1]
    gy, gz = ACC.TACH_GROMMET_YZ
    if end.X > FIREWALL_FWD_X or abs(end.Y - gy) > 0.5 or abs(end.Z - gz) > 0.5:
        problems.append(f"tach cable does not pass the grommet: ends at {tuple(end)}")

    print("Building the installed C172P powerplant for context...", flush=True)
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_installation import installation_parts

    own = {p.label for p in accessories}
    context = [lp.solid for lp in installation_parts(livery=False) if lp.solid.label.split("__")[-1] not in own]
    boxes = {id(s): s.bounding_box() for s in context}

    nearest: dict[str, tuple[float, str]] = {}
    overlaps, close = [], []
    tested = 0
    for acc in accessories:
        abb = acc.bounding_box()
        for other in context:
            if not _near(abb, boxes[id(other)], SCREEN_MM):
                continue
            tested += 1
            inter = acc.intersect(other)
            vol = sum(s.volume for s in inter.solids()) if inter is not None else 0.0
            if vol > 1e-3 and not _expected(acc.label, other.label):
                overlaps.append([acc.label, other.label, round(vol, 3)])
                continue
            if _expected(acc.label, other.label):
                continue
            d = acc.distance_to(other)
            if acc.label not in nearest or d < nearest[acc.label][0]:
                nearest[acc.label] = (d, other.label)
            if d < MIN_CLEARANCE_MM:
                close.append([acc.label, other.label, round(d, 2)])

    problems += [f"overlap {a} / {b}: {v} mm3" for a, b, v in overlaps]
    problems += [f"clearance {a} / {b}: {d} mm (< {MIN_CLEARANCE_MM})" for a, b, d in close]

    report = {
        "parts": len(accessories),
        "pairs_tested": tested,
        "adapter_seat": seat.__dict__,
        "pump_seat": pump_seat.__dict__,
        "nearest": {k: {"mm": round(v[0], 2), "to": v[1]} for k, v in nearest.items() if k in MAIN_PARTS},
        "overlaps": overlaps,
        "too_close": close,
        "problems": problems,
    }
    (args.out / "c172p_engine_accessories.json").write_text(json.dumps(report, indent=2, default=str))
    for k, v in report["nearest"].items():
        print(f"  {k}: {v['mm']} mm to {v['to']}")
    if problems:
        print("FAIL:\n  " + "\n  ".join(problems))
        return 1
    print(f"PASS: {len(accessories)} accessory solids, {tested} pairs tested, 0 overlaps, "
          f"all clear by {MIN_CLEARANCE_MM} mm or more")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
