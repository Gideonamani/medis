"""Check the C172P vacuum pump stack and tachometer cable against the housing ports and the installed powerplant.

    python scripts/check_c172p_engine_accessories.py [--out DIR]

It fails when:

* a part is not one valid solid;
* the 61098 adapter does not seat on the housing's `vacuum_pad` port, or the 211CC pump on the adapter's `pump_pad`
  (origins one gasket apart, faces opposed, stud holes within 0.05 mm);
* the tach cable nut does not sit on the `tach_drive` port;
* the cable does not run through the NAS557-4A grommet: the bore is read from the installed grommet solid (its inner
  cylinder), and the cable's own cross-section, cut from the cable solid at the grommet's fore and aft faces and at the
  firewall sheet, must lie inside that bore;
* any accessory solid overlaps any installed solid, with no exceptions;
* an accessory comes closer than MIN_CLEARANCE_MM to an installed solid, except the housing contacts in
  HOUSING_CONTACTS and the snug fits in SNUG_FITS (the cable in its grommet and the firewall hole), which must still
  clear by SNUG_MIN_MM;
* two accessory solids overlap, or touch without being listed in STACK_CONTACTS, or a listed contact comes apart, or
  an accessory touches no other accessory or installed part (floating).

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
from scripts.cad_component_exports import validate_parts  # noqa: E402

MIN_CLEARANCE_MM = 3.0
SNUG_MIN_MM = 0.2
TOUCH_MM = 0.01
SCREEN_MM = 40.0
GROMMET = "NAS557-4A_Tachometer_Grommet"
FIREWALL_SHEET = "0553006-207_Firewall_Bulkhead_Sheet"
HOUSING = "21A21533-05_Accessory_housing_casting"
# Accessory faces that bear on the housing by design: (accessory label prefix, installed label fragment).
# These may touch the housing, never overlap it.
HOUSING_CONTACTS = (
    ("61183_", HOUSING),
    ("Tachometer_Cable_Housing_Nut", HOUSING),
)
# Close fits by design: may sit closer than MIN_CLEARANCE_MM, never touch or overlap.
SNUG_FITS = (
    ("61098_", HOUSING),  # seated on the housing pad through the 0.8 mm 61183 gasket
    ("C172P_Tachometer_Drive_Cable", GROMMET),
    ("C172P_Tachometer_Drive_Cable", FIREWALL_SHEET),
)
# Accessory-to-accessory faces that touch by design (label prefixes, either order). Everything else must not touch.
STACK_CONTACTS = (
    ("61183_Accessory_adapter_gasket", "61098_Vacuum_pump_drive_adapter"),
    ("61098_Vacuum_pump_drive_adapter", "8313_Vacuum_pump_gasket"),
    ("61098_Vacuum_pump_drive_adapter", "Vacuum_pump_stud_"),  # studs set in the adapter's tapped holes
    ("211CC_Dry_air_pump_body", "Vacuum_pump_nut_"),  # nuts bear on the pump flange
    ("8313_Vacuum_pump_gasket", "211CC_Dry_air_pump_body"),
    ("211CC_Dry_air_pump_body", "211CC_End_cover"),
    ("211CC_Dry_air_pump_body", "211CC_Drive_coupling"),
    ("211CC_Dry_air_pump_body", "211CC_Inlet_nipple"),
    ("211CC_End_cover", "211CC_Outlet_nipple"),
    ("Tachometer_Cable_Housing_Nut", "Tachometer_Cable_Ferrule"),
    ("Tachometer_Cable_Ferrule", "C172P_Tachometer_Drive_Cable"),
)
MAIN_PARTS = ("211CC_Dry_air_pump_body", "211CC_End_cover", "211CC_Inlet_nipple", "211CC_Outlet_nipple",
              "61098_Vacuum_pump_drive_adapter", "C172P_Tachometer_Drive_Cable", "Tachometer_Cable_Housing_Nut")


def _near(a: bd.BoundBox, b: bd.BoundBox, margin: float) -> bool:
    return all(lo - margin <= top and bottom - margin <= hi
               for lo, hi, bottom, top in zip(a.min, a.max, b.min, b.max))


def _match(pairs, a: str, b: str, *, both_ways: bool = False) -> bool:
    hit = any(a.startswith(x) and y in b for x, y in pairs)
    if both_ways:
        hit = hit or any(b.startswith(x) and a.startswith(y) for x, y in pairs) \
            or any(a.startswith(x) and b.startswith(y) for x, y in pairs)
    return hit


def _overlap(a: bd.Shape, b: bd.Shape) -> float:
    inter = a.intersect(b)
    return sum(s.volume for s in inter.solids()) if inter is not None else 0.0


def _grommet_bore(grommet: bd.Solid) -> tuple[float, float, float, float, float]:
    """(radius, axis Y, axis Z, X aft face, X fwd face) of the grommet's bore, read from its inner cylinder face."""
    cyls = [f for f in grommet.faces() if f.geom_type == bd.GeomType.CYLINDER]
    if not cyls:
        raise ValueError(f"{grommet.label}: no cylindrical faces")
    inner = min(cyls, key=lambda f: f.radius)
    axis = inner.axis_of_rotation
    if abs(abs(axis.direction.X) - 1.0) > 1e-6:
        raise ValueError(f"{grommet.label}: bore axis {axis.direction} is not along X")
    bb = grommet.bounding_box()
    return inner.radius, axis.position.Y, axis.position.Z, bb.min.X, bb.max.X


def _cable_section(cable: bd.Solid, x: float) -> bd.BoundBox | None:
    """Bounding box of the cable's cross-section in a 0.05 mm slice at X = x (None if the cable is not there)."""
    cbb = cable.bounding_box()
    slab = bd.Pos(x, cbb.center().Y, cbb.center().Z) * bd.Box(0.05, cbb.size.Y + 10, cbb.size.Z + 10)
    inter = cable.intersect(slab)
    if inter is None or not inter.solids():
        return None
    return bd.Compound(list(inter.solids())).bounding_box()


def _check_grommet_pass(cable: bd.Solid, grommet: bd.Solid, sheet: bd.Solid, problems: list[str]) -> dict:
    r, ay, az, x_aft, x_fwd = _grommet_bore(grommet)
    sbb = sheet.bounding_box()
    out = {"bore_radius": round(r, 3), "bore_axis_yz": [round(ay, 3), round(az, 3)], "sections": {}}
    for where, x in (("grommet fwd face", x_fwd - 0.05), ("grommet aft face", x_aft + 0.05),
                     ("firewall sheet", 0.5 * (sbb.min.X + sbb.max.X))):
        sec = _cable_section(cable, x)
        if sec is None:
            problems.append(f"tach cable does not reach the {where} (X {x:.2f})")
            continue
        # a round section's box: its centre's offset from the bore axis plus its half-width must stay inside the bore
        off = ((sec.center().Y - ay) ** 2 + (sec.center().Z - az) ** 2) ** 0.5
        half = 0.5 * max(sec.size.Y, sec.size.Z)
        out["sections"][where] = {"x": round(x, 2), "centre_offset": round(off, 3), "half_width": round(half, 3)}
        if off + half > r:
            problems.append(f"tach cable outside the {GROMMET} bore at the {where}: centre {off:.2f} mm off axis, "
                            f"half-width {half:.2f} mm, bore radius {r:.2f} mm")
    return out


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

    # Accessory against accessory: no overlaps, touching only where STACK_CONTACTS says, and every listed contact held.
    stack_contacts, stack_overlaps, stray_touches = [], [], []
    touches: dict[str, int] = {p.label: 0 for p in accessories}
    for i, a in enumerate(accessories):
        for b in accessories[i + 1:]:
            listed = _match(STACK_CONTACTS, a.label, b.label, both_ways=True)
            if not _near(a.bounding_box(), b.bounding_box(), MIN_CLEARANCE_MM):
                if listed:
                    problems.append(f"stack contact {a.label} / {b.label} has come apart")
                continue
            vol = _overlap(a, b)
            if vol > 1e-3:
                stack_overlaps.append([a.label, b.label, round(vol, 3)])
                continue
            d = a.distance_to(b)
            if d < TOUCH_MM:
                touches[a.label] += 1
                touches[b.label] += 1
                (stack_contacts if listed else stray_touches).append([a.label, b.label])
            elif listed:
                problems.append(f"stack contact {a.label} / {b.label} has come apart: {d:.3f} mm")
    problems += [f"overlap {a} / {b}: {v} mm3 (accessory against accessory)" for a, b, v in stack_overlaps]
    problems += [f"unlisted contact {a} / {b} (accessory against accessory)" for a, b in stray_touches]

    print("Building the installed C172P powerplant for context...", flush=True)
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_installation import installation_parts

    own = {p.label for p in accessories}
    context = [lp.solid for lp in installation_parts(livery=False) if lp.solid.label.split("__")[-1] not in own]
    boxes = {id(s): s.bounding_box() for s in context}

    grommet = next(s for s in context if s.label.split("__")[-1] == GROMMET)
    sheet = next(s for s in context if s.label.split("__")[-1] == FIREWALL_SHEET)
    cable = next(p for p in cable_parts if p.label == "C172P_Tachometer_Drive_Cable")
    grommet_pass = _check_grommet_pass(cable, grommet, sheet, problems)

    nearest: dict[str, tuple[float, str]] = {}
    overlaps, close = [], []
    tested = 0
    for acc in accessories:
        abb = acc.bounding_box()
        for other in context:
            if not _near(abb, boxes[id(other)], SCREEN_MM):
                continue
            tested += 1
            vol = _overlap(acc, other)
            if vol > 1e-3:
                overlaps.append([acc.label, other.label, round(vol, 3)])
                continue
            d = acc.distance_to(other)
            if d < TOUCH_MM:
                touches[acc.label] += 1
            if _match(HOUSING_CONTACTS, acc.label, other.label):
                continue
            floor = SNUG_MIN_MM if _match(SNUG_FITS, acc.label, other.label) else MIN_CLEARANCE_MM
            if acc.label not in nearest or d < nearest[acc.label][0]:
                nearest[acc.label] = (d, other.label)
            if d < floor:
                close.append([acc.label, other.label, round(d, 2), floor])

    problems += [f"overlap {a} / {b}: {v} mm3" for a, b, v in overlaps]
    problems += [f"clearance {a} / {b}: {d} mm (< {f})" for a, b, d, f in close]
    problems += [f"{label} touches nothing (floating)" for label, n in touches.items() if n == 0]

    report = {
        "parts": len(accessories),
        "pairs_tested": tested,
        "adapter_seat": seat.__dict__,
        "pump_seat": pump_seat.__dict__,
        "nearest": {k: {"mm": round(v[0], 2), "to": v[1]} for k, v in nearest.items() if k in MAIN_PARTS},
        "grommet_pass": grommet_pass,
        "stack_contacts": stack_contacts,
        "overlaps": overlaps + stack_overlaps,
        "too_close": close,
        "problems": problems,
    }
    (args.out / "c172p_engine_accessories.json").write_text(json.dumps(report, indent=2, default=str))
    for k, v in report["nearest"].items():
        print(f"  {k}: {v['mm']} mm to {v['to']}")
    if problems:
        print("FAIL:\n  " + "\n  ".join(problems))
        return 1
    print(f"PASS: {len(accessories)} accessory solids, {tested} installed pairs tested, 0 overlaps, "
          f"{len(stack_contacts)} stack contacts as listed, cable inside the {GROMMET} bore")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
