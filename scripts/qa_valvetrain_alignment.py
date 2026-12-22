"""Alignment gate for the camshaft / tappets / gear train / rods against the crankcase and crankshaft.

Run with:  PYTHONPATH=. cad run scripts/qa_valvetrain_alignment.py

Checks on the built geometry (small probes, no large-slab booleans):
  1. Every tappet axis lies inside an open crankcase tappet bore with boss metal around it
     (lobe-to-tappet contact is covered by the interference sweep in assemblies/phase1_core_sweep.py).
  2. Every cam journal sits inside the case cam bore with metal around it (bulkhead present).
  3. The crankpin really is where piston_rod.py puts each rod (probe on the built crankshaft) at
     8 crank angles -> catches any crank-rotation sign mismatch.
  4. The 8-DP gear outlines (crank 13T / idlers 26T / cam 26T) have zero overlap at 8 angles,
     and the cam turns at half crank speed in the crank's direction.
"""

from __future__ import annotations

import math
import sys

import build123d as bd

from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.subassemblies import camshaft as CS
from engines.lycoming_io320_b1a.subassemblies.crankcase import build_crankcase_half
from families.lycoming_parallel_valve.cranktrain.crankshaft import _involute_spur_gear_face_yz, build_crankshaft

ANGLES = (0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0)


def solid_at(part, x, y, z, s=1.0) -> bool:
    i = part & bd.Box(s, s, s).moved(bd.Location((x, y, z)))
    return bool(i) and i.volume > 0.5 * s ** 3


def main() -> int:
    fails: list[str] = []
    halves = {+1: build_crankcase_half(+1), -1: build_crankcase_half(-1)}

    # 1. tappet bores
    for n, st in I.CYLINDERS.items():
        case = halves[st.bank_sign]
        for k, dx in enumerate(I.TAPPET_BOSS_DX):
            x = st.x + dx
            for yy in (30.0, 60.0, 90.0):
                if solid_at(case, x, st.bank_sign * yy, I.TAPPET_BOSS_Z):
                    fails.append(f"tappet bore blocked cyl{n}/{k} at |Y|={yy}")
            if not solid_at(case, x, st.bank_sign * 60.0, I.TAPPET_BOSS_Z + 0.5 * S.tappet_bore_id + 3.0):
                fails.append(f"no tappet boss wall around cyl{n}/{k}")
    # 2. journals in bores, bulkhead metal around them
    for tag, xa, xf in CS.CAM_JOURNALS:
        xm = 0.5 * (xa + xf)
        for side in (+1, -1):
            if solid_at(halves[side], xm, side * 5.0, CS.CAM_Z + CS.JOURNAL_R - 1.0):
                fails.append(f"cam bore blocked at {tag} journal")
            if not solid_at(halves[side], xm, side * 5.0, CS.CAM_Z + 0.5 * S.camshaft_case_bore + 4.0):
                fails.append(f"no bulkhead metal around {tag} journal (side {side})")
    # 3. crankpin positions used by piston_rod.py
    for deg in ANGLES:
        crank = build_crankshaft(deg, include_rear_gear=False)
        forging = max(crank.solids(), key=lambda s: s.volume)
        a = math.radians(I.CRANK_ROTATION_SIGN * deg)
        for n, st in I.CYLINDERS.items():
            py0, pz0 = st.crankpin_vec_yz
            py = py0 * math.cos(a) - pz0 * math.sin(a)
            pz = py0 * math.sin(a) + pz0 * math.cos(a)
            # crankpin metal 22 mm outboard of the pin centre (outside the hollow pin bore, inside Ø54 pin)
            r = math.hypot(py, pz)
            qy, qz = py + 22.0 * py / r, pz + 22.0 * pz / r
            ok = solid_at(forging, st.x, qy, qz)
            # (at the pin's own X station the only metal is the pin, so a wrong-sign position lands in empty bay)
            if not ok:
                fails.append(f"crankpin {n} not at piston_rod position @ {deg}")
    # 4. gear mesh
    for deg in ANGLES:
        ph = CS.gear_phases(deg)
        cf = _involute_spur_gear_face_yz(I.CRANK_GEAR_TEETH, I.GEAR_MODULE).rotate(bd.Axis.Z, I.CRANK_ROTATION_SIGN * deg)
        ul, lr = I.IDLER_GEAR_CENTERS_YZ
        fu = CS._gear_face(I.IDLER_GEAR_TEETH, I.GEAR_MODULE, ph["idler_ul"]).moved(bd.Location((ul[0], ul[1], 0)))
        fl = CS._gear_face(I.IDLER_GEAR_TEETH, I.GEAR_MODULE, ph["idler_lr"]).moved(bd.Location((lr[0], lr[1], 0)))
        fc = CS._gear_face(I.CAM_GEAR_TEETH, I.GEAR_MODULE, ph["cam"]).moved(bd.Location((0, CS.CAM_Z, 0)))
        for name, a_, b_ in (("crank/UL", cf, fu), ("crank/LR", cf, fl), ("UL/cam", fu, fc)):
            i = a_ & b_
            area = sum(f.area for f in i.faces()) if i else 0.0
            if area > 1e-3:
                fails.append(f"gear overlap {name} @ {deg}: {area:.3f} mm2")
    # cam speed: rotating crank by one crank-gear pitch advances the cam phase by half that angle
    p0, p1 = CS.gear_phases(0.0)["cam"], CS.gear_phases(24.0)["cam"]
    if abs(((p1 - p0) % (360.0 / I.CAM_GEAR_TEETH)) - (12.0 % (360.0 / I.CAM_GEAR_TEETH))) > 1e-6:
        fails.append("cam gear phase does not follow half crank speed")

    for f in fails:
        print("[FAIL]", f)
    print(f"valvetrain alignment: {'PASS' if not fails else 'FAIL'} ({len(fails)} failures; "
          f"{len(I.CYLINDERS) * 2} tappets, {len(CS.CAM_JOURNALS)} journals, {len(ANGLES)} crank angles)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
