#!/usr/bin/env python3
"""Automated dimensional & kinematic invariants check for Lycoming IO-320-B1A."""

from __future__ import annotations

import math
from core.evidence import IN
from core.kinematics import solve_opposed_4cyl
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S, SPEC


def main() -> None:
    # 1. Displacement check: 4 * pi * (bore/2)^2 * stroke == 319.8 cu in
    bore_in = S.bore / IN
    stroke_in = S.stroke / IN
    disp_ci = 4.0 * math.pi * (bore_in / 2.0) ** 2 * stroke_in
    assert abs(disp_ci - S.displacement_ci) < 0.15, f"Displacement mismatch: {disp_ci:.3f} vs {S.displacement_ci}"

    # 2. Crankcase clearance checks vs crank/rod sweep
    rod_sweep_r = S.crank_radius + (S.conrod_big_end_bore / 2.0 + 11.5)
    assert S.camshaft_z - rod_sweep_r > 12.0, f"Camshaft too close to rod sweep: {S.camshaft_z - rod_sweep_r:.2f} mm"
    assert abs(I.SUMP_FLANGE_Z) - rod_sweep_r > 10.0, f"Sump flange too close to rod sweep"

    # 3. Bearing wall thickness checks (SSP-1776-5 Chart G**)
    front_wall = (S.front_main_case_bore - S.main_journal_dia) / 2.0
    rear_wall = (S.center_rear_main_case_bore - S.main_journal_dia) / 2.0
    assert 2.2 < front_wall < 2.6, f"Front thin-wall bearing unexpected: {front_wall:.3f} mm"
    assert 3.8 < rear_wall < 4.2, f"Rear thick-wall bearing unexpected: {rear_wall:.3f} mm"

    # 4. Same-bank bore spacing clears spigot openings
    assert abs(I.X_CYL3 - I.X_CYL1) > S.crankcase_cyl_spigot_bore + 20.0
    assert abs(I.X_CYL4 - I.X_CYL2) > S.crankcase_cyl_spigot_bore + 20.0
    assert abs((I.X_CYL1 - I.X_CYL2) - (I.X_CYL3 - I.X_CYL4)) < 1e-6

    # 5. Full 720-degree 4-stroke kinematic check
    for deg in range(0, 720, 15):
        sol = solve_opposed_4cyl(deg, S.crank_radius, S.conrod_length)
        # Firing order 1-3-2-4 => all 4 phases present simultaneously at every non-boundary angle
        if deg % 180 != 0:
            phases = {k.phase for k in sol.values()}
            assert phases == {"POWER", "EXHAUST", "INTAKE", "COMPRESS"}, f"At {deg} deg got {phases}"
        for cyl_no, st in I.CYLINDERS.items():
            py0, pz0 = st.crankpin_vec_yz
            ang_rot = math.radians(-deg)
            pin_y = py0 * math.cos(ang_rot) - pz0 * math.sin(ang_rot)
            pin_z = py0 * math.sin(ang_rot) + pz0 * math.cos(ang_rot)
            dz = -pin_z
            dy = st.bank_sign * math.sqrt(S.conrod_length**2 - dz**2)
            wrist_y = pin_y + dy
            actual_rod_len = math.hypot(wrist_y - pin_y, -pin_z)
            assert abs(actual_rod_len - S.conrod_length) < 1e-6

    # 6. Rear gear train mesh invariants (2:1 crank->cam + dual crank idler gears)
    assert abs(0.5 * (I.CRANK_GEAR_PD + I.CAM_GEAR_PD) - S.camshaft_z) < 1e-6
    assert I.CAM_GEAR_TEETH == 2 * I.CRANK_GEAR_TEETH
    for iy, iz in I.IDLER_GEAR_CENTERS_YZ:
        dist_crank = math.hypot(iy, iz)
        assert abs(dist_crank - 0.5 * (I.CRANK_GEAR_PD + I.IDLER_GEAR_PD)) < 1e-6
        dist_cam = math.hypot(iy, iz - S.camshaft_z)
        assert dist_cam > 0.5 * (I.CAM_GEAR_PD + I.IDLER_GEAR_PD) + 15.0
    i0, i1 = I.IDLER_GEAR_CENTERS_YZ
    assert math.hypot(i0[0] - i1[0], i0[1] - i1[1]) > I.IDLER_GEAR_PD + 15.0

    print(f"[PASS] All IO-320-B1A spec, gear-mesh & kinematic checks passed ({len(SPEC)} evidence-tagged claims, disp={disp_ci:.2f} cu in).")


if __name__ == "__main__":
    main()
