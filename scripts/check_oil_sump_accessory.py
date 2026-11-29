"""Verify STEP round-trip, the rear casting split and the IO-320-B1A CAD interfaces."""

from __future__ import annotations

import argparse
from itertools import combinations
import json
from pathlib import Path

import build123d as bd
from OCP.BRepCheck import BRepCheck_Analyzer

from core import castings as C
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.subassemblies import oil_sump_accessory as rear
from engines.lycoming_io320_b1a.subassemblies.camshaft import CAM_GEAR_X, IDLER_TEETH_X
from engines.lycoming_io320_b1a.subassemblies.oil_pump_78528 import PUMP_MOUNT_YZ

LIMIT = .05  # mm³ numerical overlap allowance
STEM = "io320_b1a_oil_sump_accessory_rev02"


def volume(shape):
    return sum(solid.volume for solid in shape.solids()) if shape is not None else 0.0


def overlap(first, second):
    a, b = first.bounding_box(), second.bounding_box()
    if any(hi <= lo + .00001 for hi, lo in zip(a.max, b.min)):
        return 0.0
    if any(hi <= lo + .00001 for hi, lo in zip(b.max, a.min)):
        return 0.0
    return volume(first.intersect(second))


def sweeps():
    """Radial tooth envelopes use the existing gear profiles and full rotations."""
    tip_add = .92 * I.GEAR_MODULE
    sample = [
        ("crank_teeth", (0.0, 0.0), (I.X_CRANK_GEAR_HUB_AFT + 8.0, I.X_CRANK_GEAR_HUB_AFT + 22.5), I.CRANK_GEAR_PD + 2 * tip_add),
        ("crank_drive_hub", (0.0, 0.0), (I.X_CRANK_GEAR_HUB_AFT, I.X_CRANK_GEAR_HUB_AFT + 8.0), S.crank_gear_hub_od + 2.0),
        ("cam_teeth", (0.0, S.camshaft_z), CAM_GEAR_X, I.CAM_GEAR_PD + 2 * tip_add),
        ("tach_shaft", (0.0, S.camshaft_z), (CAM_GEAR_X[0] - 9, CAM_GEAR_X[0]), 17.0),
    ]
    sample.extend((f"idler_{i + 1}_teeth", yz, IDLER_TEETH_X, I.IDLER_GEAR_PD + 2 * tip_add)
                  for i, yz in enumerate(I.IDLER_GEAR_CENTERS_YZ))
    sample.append(("fuel_pump_idler_eccentric", I.IDLER_GEAR_CENTERS_YZ[0], (IDLER_TEETH_X[0] - 7, IDLER_TEETH_X[0]), 44.0))
    return {label: C.cyl_x(*interval, dia, *yz) for label, yz, interval, dia in sample}


def lock_parts(parts):
    names = [p.label for p in parts]
    assert len(parts) == len(set(names)) == 18, names
    for part in parts:
        assert len(part.solids()) == 1 and part.volume > 0 and part.is_valid, part.label
        assert min(part.bounding_box().size) > 0, part.label
        assert BRepCheck_Analyzer(part.wrapped).IsValid(), part.label


def bolting(parts, case):
    sump, sump_gasket, housing, housing_gasket = parts
    findings = []
    for x, y in rear._pair(I.SUMP_CASE_BOLT_XY + I.ACCESSORY_SUMP_BOLT_XY):
        z = I.SUMP_FLANGE_Z
        probe = C.cyl_along((x, y, z - 5), (x, y, z + 4), 6.0)
        neighbors = [sump, sump_gasket]
        neighbors += list(case) if (x, abs(y)) in I.SUMP_CASE_BOLT_XY else [housing]
        value = max(overlap(probe, solid) for solid in neighbors)
        if value > LIMIT:
            findings.append((x, y, "sump", value))
    for y, z in I.ACCESSORY_CASE_BOLT_YZ:
        for side in (1, -1):
            x = I.X_CRANKCASE_REAR
            probe = C.cyl_x(x - 5, x + 4, 6.0, side * y, z)
            value = max(overlap(probe, solid) for solid in [housing, housing_gasket, *case])
            if value > LIMIT:
                findings.append((side * y, z, "accessory housing", value))
    return findings


def audit(model, case, crank_gear):
    lock_parts(model.children)
    by_name = {p.label: p for p in model.children}
    sump = by_name["74513_Oil_sump_casting"]
    sump_gasket = by_name["LW-13353_Oil_sump_gasket"]
    housing = by_name["76112_Accessory_housing_casting"]
    housing_gasket = by_name["73818_Accessory_housing_gasket"]
    pump = by_name["78528_Oil_pump_body"]
    pump_drive = by_name["61174_Oil_pump_drive_shaft"]
    measured = {}
    pairs = list(combinations(model.children, 2))
    for index, solid in enumerate(case, 1):
        solid.label = f"Existing_crankcase_half_{index}"
        pairs.extend((part, solid) for part in model.children)
    for label, sweep in sweeps().items():
        sweep.label = label
        pairs.extend((part, sweep) for part in (housing, housing_gasket, pump))
    if crank_gear is not None:
        pairs.append((pump_drive, crank_gear))
    for first, second in pairs:
        result = overlap(first, second)
        if result > LIMIT:
            measured[f"{first.label} / {second.label}"] = round(result, 5)
    outlets = {}
    for index, (dx, dz, _) in enumerate(rear._OUTLETS):
        x, z = I.X_CRANKCASE_REAR + dx, I.SUMP_FLANGE_Z + dz
        for side in (1, -1):
            y0, y1 = side * 190.0, side * 167.0
            probe = C.cyl_along((x, y0, z), (x, y1, z), S.sump_outlet_bore - 1.0)
            solid = [part for part in model.children if part.label.startswith(f"69602_{'forward' if index == 0 else 'rear'}_{'port' if side > 0 else 'starboard'}")][0]
            outlets[solid.label] = round(overlap(probe, sump) + overlap(probe, solid), 5)
    assert all(value <= LIMIT for value in outlets.values()), outlets
    _, cores, _, _ = rear._induction()
    induction = cores[0].fuse(*cores[1:])
    assert induction.is_valid and len(induction.solids()) == 1
    return {
        "connected_induction_voids": 1,
        "crank_drive_slot_checked_at_indexed_pose": crank_gear is not None,
        "validated_step_solids": len(model.solids()),
        "pair_checks": len(pairs),
        "overlap_threshold_mm3": LIMIT,
        "interferences_mm3": measured,
        "blocked_bolt_axes": bolting((sump, sump_gasket, housing, housing_gasket), case),
        "bolt_axes_checked": 2 * (len(I.SUMP_CASE_BOLT_XY) + len(I.ACCESSORY_SUMP_BOLT_XY) + len(I.ACCESSORY_CASE_BOLT_YZ)),
        "outlet_opening_probe_interference_mm3": outlets,
        "castings_bbox_mm": {
            item.label: [round(v, 3) for v in item.bounding_box().size]
            for item in (sump, housing)
        },
    }


def check_pump_78528(model):
    """Check the new photo-derived body at the mated housing and pickup passage."""
    parts = {p.label: p for p in model.children}
    body = parts["78528_Oil_pump_body"]
    housing = parts["76112_Accessory_housing_casting"]
    mount = rear._HOUSING_INNER_BACK + 0.04
    probe = C.cyl_x(mount - .3, mount + 4.0, rear._PICKUP_DIAMETER - 1.0, *rear._PUMP_OIL_IN_YZ)
    blocked = overlap(probe, body) + overlap(probe, housing)
    mount_bores = []
    for axis in PUMP_MOUNT_YZ:
        bolt_probe = C.cyl_x(mount - .1, mount + S.accessory_pump_standoff + .1, 7.9, *axis)
        mount_bores.append(round(overlap(bolt_probe, body), 5))
    assert blocked <= LIMIT, ("pickup mouth overlap", blocked)
    assert all(value <= LIMIT for value in mount_bores), mount_bores
    return {
        "pickup_mouth_probe_mm": rear._PICKUP_DIAMETER - 1.0,
        "pickup_mouth_probe_overlap_mm3": round(blocked, 5),
        "pump_bolt_axes": len(mount_bores),
        "pump_bolt_probe_overlaps_mm3": mount_bores,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", required=True, type=Path)
    parser.add_argument("--crank-gear", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--step", type=Path, help="Audit an existing STEP instead of rebuilding")
    parser.add_argument("--pump-78528", action="store_true", help="Check the refined pump pickup and mounting holes")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.step:
        step = args.step
    else:
        step = args.output / f"{STEM}.step"
        native = rear.build_oil_sump_and_accessory_housing()
        lock_parts(native.children)
        assert bd.export_step(native, step)
    reopened = bd.import_step(step)
    case = bd.import_step(args.case).solids()
    assert len(case) == 2 and all(solid.is_valid for solid in case)
    crank_gear = bd.import_step(args.crank_gear) if args.crank_gear else None
    assert crank_gear is None or len(crank_gear.solids()) == 1
    result = audit(reopened, case, crank_gear)
    if args.pump_78528 or not args.step:
        result.update(check_pump_78528(reopened))
    (args.output / "io320_b1a_oil_sump_accessory_qa.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    assert not result["blocked_bolt_axes"], result["blocked_bolt_axes"]
    assert not result["interferences_mm3"], result["interferences_mm3"]
    assert bd.export_gltf(reopened, args.output / f"{STEM}.glb", binary=True, linear_deflection=.22, angular_deflection=.20)


if __name__ == "__main__":
    main()
