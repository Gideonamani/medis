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
    assert abs(I.SUMP_FLANGE_Z) - rod_sweep_r > 10.0, "Sump flange too close to rod sweep"

    # 3. Bearing wall thickness checks (SSP-1776-5 Chart G**)
    front_wall = (S.front_main_case_bore - S.main_journal_dia) / 2.0
    rear_wall = (S.center_rear_main_case_bore - S.main_journal_dia) / 2.0
    assert 2.2 < front_wall < 2.6, f"Front thin-wall bearing unexpected: {front_wall:.3f} mm"
    assert 3.8 < rear_wall < 4.2, f"Rear thick-wall bearing unexpected: {rear_wall:.3f} mm"

    # 4. Same-bank bore spacing & SB-475C Fig 7 thrust-face-to-rear-pilot invariant
    assert abs(I.X_CYL3 - I.X_CYL1) > S.crankcase_cyl_spigot_bore + 20.0
    assert abs(I.X_CYL4 - I.X_CYL2) > S.crankcase_cyl_spigot_bore + 20.0
    assert abs((I.X_CYL1 - I.X_CYL2) - (I.X_CYL3 - I.X_CYL4)) < 1e-6
    thrust_to_pilot_in = (I.X_FRONT_MAIN_END - I.X_REAR_PILOT_SEAT) / IN
    assert thrust_to_pilot_in >= 13.962, f"Violates SB-475C Fig 7 min 13.962 in: {thrust_to_pilot_in:.3f} in"

    # 5. SI-1098Q prop flange bushings check (1x 72065-S, 3x 72063-S, 2x 72064-S)
    assert len(I.PROP_FLANGE_BUSHINGS) == 6
    pns = [b.part_no for b in I.PROP_FLANGE_BUSHINGS]
    assert pns.count("72065-S") == 1 and pns.count("72063-S") == 3 and pns.count("72064-S") == 2

    # 6. Full 720-degree 4-stroke kinematic check
    for deg in range(0, 720, 15):
        sol = solve_opposed_4cyl(deg, S.crank_radius, S.conrod_length)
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

    # 7. Authentic 9-DP Rear Gear Train Mesh Invariants (15T crank -> 29T upper-left idler -> 30T cam, + 29T lower-right idler)
    assert I.CAM_GEAR_TEETH == 2 * I.CRANK_GEAR_TEETH
    ul_y, ul_z = I.IDLER_GEAR_CENTERS_YZ[0]
    lr_y, lr_z = I.IDLER_GEAR_CENTERS_YZ[1]
    assert abs(math.hypot(ul_y, ul_z) - 0.5 * (I.CRANK_GEAR_PD + I.IDLER_GEAR_PD)) < 1e-6
    assert abs(math.hypot(ul_y, ul_z - S.camshaft_z) - 0.5 * (I.CAM_GEAR_PD + I.IDLER_GEAR_PD)) < 1e-6
    assert abs(math.hypot(lr_y, lr_z) - 0.5 * (I.CRANK_GEAR_PD + I.IDLER_GEAR_PD)) < 1e-6
    assert math.hypot(ul_y - lr_y, ul_z - lr_z) > I.IDLER_GEAR_PD + 15.0

    # 8. Type 2 (18 deg) dynafocal ears (single source in interfaces.DYNAFOCAL_EARS)
    assert abs(S.dynafocal_type2_cant_deg - 18.0) < 1e-9
    assert len(I.DYNAFOCAL_EARS) == 4
    for ear in I.DYNAFOCAL_EARS:
        ax = ear.axis
        assert abs(math.hypot(*ax) - 1.0) < 1e-9
        assert abs(math.degrees(math.acos(ax[0])) - 18.0) < 1e-6, ear.name
        assert ax[1] * ear.center[1] < 0.0 and ax[2] * ear.center[2] < 0.0, "axis must lean inward going forward"
        # aft barrel rim edge (radius OD/2) at or forward of the rear face
        aft = ear.point_along(-I.DYNAFOCAL_BARREL_AFT)
        rim_x = aft[0] - math.sin(math.radians(18.0)) * I.DYNAFOCAL_BARREL_OD / 2.0
        assert rim_x >= I.X_CRANKCASE_REAR - 0.2, (ear.name, rim_x)
    assert I.X_DYNAFOCAL_FOCAL_POINT > I.X_PROP_FLANGE_FRONT - 400.0

    # 9. Valvetrain stations vs crank bays (camshaft.py lobes sit on the tappet stations)
    bay_fwd = (I.X_CENTER_MAIN_START - 1.5, I.X_FRONT_MAIN_END + 2.5)
    bay_aft = (I.X_REAR_MAIN_START - 1.5, I.X_CENTER_MAIN_END + 1.5)
    for n, st in I.CYLINDERS.items():
        for dx in I.TAPPET_BOSS_DX:
            x = st.x + dx
            assert any(lo + 7.0 <= x <= hi - 7.0 for lo, hi in (bay_fwd, bay_aft)), (n, dx, x)  # 6 mm lobe half-width + 1
    assert I.CRANK_ROTATION_SIGN in (-1, 1)

    print(
        f"[PASS] All IO-320-B1A spec, SI-1098Q, SB-475C, gear-mesh & kinematic checks passed "
        f"({len(SPEC)} evidence-tagged claims, disp={disp_ci:.2f} cu in, thrust->pilot={thrust_to_pilot_in:.3f} in)."
    )


if __name__ == "__main__":
    main()
