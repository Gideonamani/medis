"""Export the two redesigned D2J halves and rear case and check their mating interfaces."""
from __future__ import annotations

import argparse
import json
from itertools import combinations
from math import acos, degrees
from pathlib import Path

import build123d as bd
from OCP.BRepAdaptor import BRepAdaptor_Surface

from engines.lycoming_o320_d2j import interfaces as I
from engines.lycoming_o320_d2j.subassemblies import accessory_housing, crankcase, oil_sump_lw10828, rear_casting
from scripts.cad_component_exports import export_component, interferences
from scripts.check_memo import run_memo

MOUNT_AXIS_TOLERANCE_MM = 0.05
MOUNT_AXIS_TOLERANCE_DEG = 0.05
MOUNT_DIAMETERS = {round(rear_casting.BORE_DIAMETER, 4), round(rear_casting.RELIEF_DIAMETER, 4)}


def _faces_at(shape, coordinate, station):
    return [face for face in shape.faces().filter_by(bd.GeomType.PLANE)
            if abs(getattr(face.center(), coordinate) - station) < 0.01
            and abs(getattr(face.normal_at(), coordinate)) > 1 - 1e-8]


def _gasket_support(gasket, mating, coordinate, station):
    reference = _faces_at(gasket, coordinate, station)
    opposing = [face for part in mating for face in _faces_at(part, coordinate, station)]
    area = sum(face.area for face in reference)
    contact = 0.0
    for face in reference:
        for other in opposing:
            hit = face.intersect(other)
            if hit:
                contact += sum(part.area for part in hit.faces())
    return {"reference_mm2": area, "contact_mm2": contact, "support_pct": 100 * contact / area}


def _mount_report(case):
    results = {}
    # DYNAFOCAL_EARS is what the C172P truss, isolators and AN7 bolts follow; the drilled bores must lie on it.
    for legacy in I.DYNAFOCAL_EARS:
        label = legacy.name
        z = next(z for _, z in rear_casting.MOUTHS_YZ if z * legacy.sign_z > 0)
        y = legacy.sign_y * rear_casting.MOUTHS_YZ[0][0]
        frame = rear_casting.ear_frame(y, z)
        coaxial = []
        half = case.children[0 if legacy.sign_y > 0 else 1]
        for face in half.faces().filter_by(bd.GeomType.CYLINDER):
            cylinder = BRepAdaptor_Surface(face.wrapped).Cylinder()
            loc, direction = cylinder.Location(), cylinder.Axis().Direction()
            point = bd.Vector(loc.X(), loc.Y(), loc.Z())
            axis = bd.Vector(direction.X(), direction.Y(), direction.Z())
            if abs(axis.dot(frame.z_dir)) > 1 - 1e-8 and (point - frame.origin).cross(frame.z_dir).length < 0.01:
                coaxial.append(round(2 * cylinder.Radius(), 4))
        legacy_axis = bd.Vector(legacy.axis)
        delta = frame.origin - bd.Vector(legacy.center)
        results[label] = {
            "face_center_mm": list(frame.origin),
            "axis": list(frame.z_dir),
            "diameters_mm": sorted(set(coaxial)),
            "offset_to_truss_axis_mm": delta.cross(legacy_axis).length,
            "angle_to_truss_axis_deg": degrees(acos(max(-1, min(1, legacy_axis.dot(frame.z_dir))))),
        }
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with run_memo():
        case = crankcase.build_crankcase()
        housing, gasket, *_ = accessory_housing.accessory_housing_components()
        sump, sump_gasket, *_ = oil_sump_lw10828.sump_components()
        base = [*case.children, housing, gasket, sump_gasket, sump]
        assembly = bd.Compound(label="D2J_Rebuilt_Case_and_Housing", children=base)
        exported = export_component(assembly, args.out, "d2j", "rebuilt_castings")
        left, right, casting, seal, pan_seal, pan = exported.children
        interfaces = {
            "case_to_73818": _gasket_support(seal, [left, right], "X", I.X_CRANKCASE_REAR),
            "housing_to_73818": _gasket_support(seal, [casting], "X", I.X_CRANKCASE_REAR - I.REAR_CASTING_GASKET),
            "case_and_housing_to_LW13353": _gasket_support(pan_seal, [left, right, casting], "Z", I.SUMP_FLANGE_Z),
            "sump_to_LW13353": _gasket_support(pan_seal, [pan], "Z", I.SUMP_FLANGE_Z - I.REAR_CASTING_GASKET),
        }
        report = {
            "native_volumes_mm3": {part.label: part.volume for part in base},
            "reopened_step_volumes_mm3": {part.label: part.volume for part in exported.children},
            "interfaces": interfaces,
            "interference": interferences(combinations(exported.children, 2)),
            "type_1_mounts": _mount_report(bd.Compound(children=[left, right])),
        }
    (args.out / "casting-rebuild.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2), flush=True)
    return int(any(hit[2] > 1.0 for hit in report["interference"]["overlaps_mm3"])
               # Each mouth needs its drilled bore and relief. Other coaxial faces are allowed: once the ears sit on the
               # bores, the family case's 66 mm sump shield around the lower bore is coaxial with it too.
               or any(not MOUNT_DIAMETERS <= set(mount["diameters_mm"]) for mount in report["type_1_mounts"].values())
               or any(mount["offset_to_truss_axis_mm"] > MOUNT_AXIS_TOLERANCE_MM
                      or mount["angle_to_truss_axis_deg"] > MOUNT_AXIS_TOLERANCE_DEG
                      for mount in report["type_1_mounts"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
