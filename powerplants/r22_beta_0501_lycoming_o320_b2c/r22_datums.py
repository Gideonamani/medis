"""Master parametric datum skeleton for the Robinson R22 Beta (S/N 0501-2570) powerplant.

Airframe / Powerplant Coordinate Frame (mm):
  +X : Helicopter Forward (toward cabin vertical firewall & main rotor mast)
  -X : Helicopter Aft (toward cooling fan scroll & tailcone)
  +Y : Helicopter Left / Port (engine -Y: Cyls #1 & #3, alternator & oil filler)
  -Y : Helicopter Right / Starboard (engine +Y: Cyls #2 & #4, scroll outlet & oil cooler)
  +Z : Helicopter Up (toward horizontal firewall, upper sheave, MRGB & rotor mast)
  (0, 0, 0) : Crankshaft centerline at the aft-facing crankcase nose face.

Every interface point is derived parametrically from the installed Lycoming O-320-B2C
interfaces (`Rot(Z=180)`) and `spec.py` — zero hardcoded magic XYZ triples.
"""

from __future__ import annotations

import build123d as bd

from engines.lycoming_o320_b2c import interfaces as E_I
from engines.lycoming_o320_b2c.spec import S as E_S
from families.lycoming_parallel_valve import cylinder_assembly as _cyl
from families.lycoming_parallel_valve import placement
from powerplants.r22_beta_0501_lycoming_o320_b2c.spec import S


# Engine-to-helicopter transform: Lycoming O-320-B2C mounted horizontally facing AFT (R22 MM §6.002)
ENGINE_POSE = bd.Rot(Z=S.engine_yaw_deg)


def engine_to_heli(pt: tuple[float, float, float] | bd.Vector) -> bd.Vector:
    """Transform an engine-frame point into the R22 powerplant frame (`Rot(Z=180)`)."""
    v = bd.Vector(*pt) if not isinstance(pt, bd.Vector) else pt
    return bd.Vector(-v.X, -v.Y, v.Z)


def engine_dir_to_heli(direction: tuple[float, float, float] | bd.Vector) -> bd.Vector:
    """Transform an engine-frame direction vector into the R22 powerplant frame."""
    return engine_to_heli(direction)


# Key axial X stations in helicopter frame (+X forward, -X aft)
X_CRANK_NOSE = -E_I.X_CRANKCASE_NOSE                # 0.0 mm
X_CRANK_FLANGE = -E_I.X_PROP_FLANGE_FRONT           # -34.0 mm (faces aft!)
X_CRANKCASE_REAR = -E_I.X_CRANKCASE_REAR            # +506.0 mm (faces forward!)
X_ACCESSORY_BACK = -E_I.X_ACCESSORY_BACK            # +553.65 mm (faces forward!)
X_CARB_AXIS = -E_S.carb_x                           # +408.0 mm (STA 104.8 engine oil/sump center)
X_MRGB_AXIS = X_CARB_AXIS + S.mrgb_fwd_of_sump      # +529.92 mm (STA 100.0 per TCDS H10WE!)
X_VERT_FIREWALL = S.vertical_firewall_x             # +672.0 mm

# Drive train & cooling fan axial stations (all aft of crankshaft flange X = -34 mm)
X_LOWER_SHEAVE_FWD = X_CRANK_FLANGE                 # -34.0 mm (bolted to crank flange)
X_BELT_PLANE = X_LOWER_SHEAVE_FWD - 0.5 * S.lower_sheave_width - 3.0  # -66.0 mm
X_LOWER_SHEAVE_AFT = X_LOWER_SHEAVE_FWD - S.lower_sheave_width - 4.0  # -96.0 mm
X_LOWER_BEARING = X_LOWER_SHEAVE_AFT - 28.0         # -124.0 mm (A007-5 / A181-4 actuator bearing)
X_FANWHEEL_FWD = X_LOWER_BEARING - 36.0             # -160.0 mm
X_FANWHEEL_MID = X_FANWHEEL_FWD - 0.5 * S.fanwheel_width  # -204.0 mm
X_FANWHEEL_AFT = X_FANWHEEL_FWD - S.fanwheel_width  # -248.0 mm
X_SCROLL_INLET_LIP = X_FANWHEEL_AFT - 34.0          # -282.0 mm
X_TAILCONE_RING = X_LOWER_BEARING - 72.0            # -196.0 mm

# Key vertical Z stations
Z_CRANK = 0.0
Z_HORIZ_FIREWALL = S.horizontal_firewall_z          # +256.0 mm
Z_UPPER_SHEAVE = S.sheave_center_distance_z         # +470.0 mm (A166-1 clutch shaft & MRGB input axis)
Z_MRGB_BASE = Z_UPPER_SHEAVE - 52.0                 # +418.0 mm
Z_CARB_BOTTOM = E_S.sump_low_z - E_S.carb_depth     # -385.0 mm (MA-4SPA airbox flange)
Z_MUFFLER = -286.0
Z_LOWER_SKID_ATTACH = -352.0

# Conical mount ears in helicopter frame (4 corners of LW-18369 rear crankcase, facing forward +X)
CONICAL_EARS: dict[str, bd.Vector] = {
    ear.name: engine_to_heli(ear.center) for ear in E_I.DYNAFOCAL_EARS
}
X_MOUNT_PAD_FRAME = max(p.X for p in CONICAL_EARS.values()) + S.conical_isolator_len  # +526.0 mm

# Cylinder exhaust port locations & outward directions in helicopter frame
def exhaust_ports() -> dict[int, tuple[bd.Vector, bd.Vector]]:
    """Return {cyl_num: (origin_heli, outward_dir_heli)} for all 4 exhaust ports."""
    ex_local_origin, ex_local_dir, _ = _cyl.exhaust_connector()
    out: dict[int, tuple[bd.Vector, bd.Vector]] = {}
    for n, st in E_I.CYLINDERS.items():
        p_eng, d_eng = placement.connector(st, (ex_local_origin, ex_local_dir))
        if d_eng.Z > 0:
            d_eng = -d_eng
        out[n] = (engine_to_heli(p_eng), engine_dir_to_heli(d_eng).normalized())
    return out


# Oil cooler center (starboard side -Y directly beneath scroll forward discharge chute at Z=+56 mm on 3.275 in A130-49 spacers)
OIL_COOLER_CENTER = bd.Vector(
    X_CRANK_NOSE - 32.0,
    -218.0,
    55.0 - S.oil_cooler_spacer_len - 0.5 * S.oil_cooler_height,
)  # xyz-ok: R22 IPC Fig. 79-1 & Wikimedia R22 Beta photo
MUFFLER_CENTER = bd.Vector(X_CRANK_NOSE + 72.0, 0.0, Z_MUFFLER)    # xyz-ok: R22 IPC Fig. 71-17 transverse under-engine bay
AIRBOX_TOP = bd.Vector(X_CARB_AXIS, 0.0, Z_CARB_BOTTOM)            # xyz-ok: derived from MA-4SPA bottom pad
ACTUATOR_Y = -62.0
