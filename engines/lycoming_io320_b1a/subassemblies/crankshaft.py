"""Lycoming IO-320-B1A Crankshaft Assembly (P/N 75012, Forging 75008).

Coordinate convention:
  - Crankshaft axis along X (Y=0, Z=0).
  - +X forward (propeller flange front face at X_PROP_FLANGE_FRONT = +62.0 mm).
  - Global crank angle `crank_deg = 0` places Cyl #1 crankpin at TDC (-Y, Z=0).
"""

from __future__ import annotations

import math
import build123d as bd
from cad import model
from cad.build123d import memo

from core.materials import Palette
from core.primitives import bolt_circle_points, hex_head, label_shape
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S

SYSTEM_TAG = "cranktrain"
EXPLODE_VECTOR = (0.0, 0.0, 0.0)


def _crank_cheek(
    x_start: float,
    x_end: float,
    pin_y: float,
    pin_z: float,
    include_counterweight: bool = True,
) -> bd.Part:
    """Build a sculpted forged crank cheek web spanning X in [min, max] with 0.5mm axial overlap."""
    thick = abs(x_end - x_start) + 1.0
    x0 = min(x_start, x_end) - 0.5
    r_main = S.main_journal_dia / 2.0 + 13.0   # ~43 mm shoulder around main journal
    r_pin = S.crankpin_dia / 2.0 + 10.5        # ~37.5 mm boss around crankpin
    throw = math.hypot(pin_y, pin_z)
    uy, uz = (pin_y / throw, pin_z / throw) if throw > 1e-6 else (-1.0, 0.0)

    with bd.BuildPart() as bp:
        plane = bd.Plane.YZ.offset(x0)
        with bd.BuildSketch(plane):
            bd.Circle(radius=r_main)
            with bd.Locations((pin_y, pin_z)):
                bd.Circle(radius=r_pin)
            if include_counterweight:
                # Forged counterweight lobe directly opposite crankpin
                with bd.Locations((-32.0 * uy, -32.0 * uz)):
                    bd.Circle(radius=42.0)
            bd.make_hull()
        bd.extrude(amount=thick)
    return bp.part


def _flying_cheek(
    x_start: float,
    x_end: float,
    pin1_y: float,
    pin1_z: float,
    pin2_y: float,
    pin2_z: float,
) -> bd.Part:
    """Build an oblique flying web directly joining opposing crankpins (1<->2 or 3<->4)."""
    thick = abs(x_end - x_start) + 1.0
    x0 = min(x_start, x_end) - 0.5
    r_pin = S.crankpin_dia / 2.0 + 11.0

    with bd.BuildPart() as bp:
        plane = bd.Plane.YZ.offset(x0)
        with bd.BuildSketch(plane):
            with bd.Locations((pin1_y, pin1_z)):
                bd.Circle(radius=r_pin)
            with bd.Locations((pin2_y, pin2_z)):
                bd.Circle(radius=r_pin)
            bd.Circle(radius=34.0)
            bd.make_hull()
        bd.extrude(amount=thick)
    return bp.part


def _spur_gear(
    x_center: float,
    pitch_dia: float,
    thickness: float,
    teeth: int = 24,
    bore_dia: float = 28.0,
) -> bd.Part:
    """Build a crisp spur timing gear along the X axis centered at x_center."""
    r_pitch = pitch_dia / 2.0
    module = pitch_dia / teeth
    r_root = r_pitch - 1.15 * module
    r_tip = r_pitch + 0.9 * module
    tooth_w = 0.46 * (math.pi * pitch_dia / teeth)

    with bd.BuildPart() as bp:
        plane = bd.Plane.YZ.offset(x_center - thickness / 2.0)
        with bd.BuildSketch(plane):
            bd.Circle(radius=r_root)
            for i in range(teeth):
                ang = i * (360.0 / teeth)
                with bd.Locations(bd.Rotation(0, 0, ang) * bd.Location((r_pitch, 0))):
                    bd.Rectangle(2.0 * (r_tip - r_root), tooth_w)
            bd.Circle(radius=bore_dia / 2.0, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=thickness)
    return bp.part


@memo
def build_crankshaft_raw() -> bd.Compound:
    """Build the Lycoming IO-320-B1A crankshaft assembly at global crank_deg = 0."""
    r_main = S.main_journal_dia / 2.0          # 30.1625 mm
    r_pin = S.crankpin_dia / 2.0               # 26.9875 mm
    r_flange = S.prop_flange_od / 2.0          # 76.2 mm
    r_bcd = S.prop_flange_bcd / 2.0            # 60.325 mm
    r_pilot = S.prop_flange_pilot_od / 2.0     # 28.575 mm
    r_nose_bore = S.prop_flange_bore_id / 2.0  # 25.4 mm

    # --- 1. Forged Crankshaft Body (webs + journals + prop flange) ---
    with bd.BuildPart() as shaft_bp:
        # Propeller flange disc
        with bd.BuildSketch(bd.Plane.YZ.offset(I.X_PROP_FLANGE_BACK)):
            bd.Circle(radius=r_flange)
        bd.extrude(amount=S.prop_flange_thickness)

        # Forward propeller hub pilot boss (hollow for constant-speed oil transfer)
        with bd.BuildSketch(bd.Plane.YZ.offset(I.X_PROP_FLANGE_FRONT)):
            bd.Circle(radius=r_pilot)
        bd.extrude(amount=14.0)

        # Neck between prop flange back and crankcase nose + oil slinger collar
        neck_len = I.X_PROP_FLANGE_BACK - I.X_FRONT_MAIN_END
        with bd.BuildSketch(bd.Plane.YZ.offset(I.X_FRONT_MAIN_END)):
            bd.Circle(radius=r_main)
        bd.extrude(amount=neck_len)

        # Oil slinger / seal collar just ahead of crankcase nose
        with bd.BuildSketch(bd.Plane.YZ.offset(6.0)):
            bd.Circle(radius=r_main + 9.0)
        bd.extrude(amount=5.0)
        with bd.BuildSketch(bd.Plane.YZ.offset(15.0)):
            bd.Circle(radius=r_main + 9.0)
        bd.extrude(amount=5.0)

        # Center main journal
        with bd.BuildSketch(bd.Plane.YZ.offset(I.X_CENTER_MAIN_END)):
            bd.Circle(radius=r_main)
        bd.extrude(amount=I.X_CENTER_MAIN_START - I.X_CENTER_MAIN_END)

        # Rear main journal + rear timing gear hub
        with bd.BuildSketch(bd.Plane.YZ.offset(I.X_TIMING_GEAR_CENTER - 10.0)):
            bd.Circle(radius=r_main)
        bd.extrude(amount=I.X_REAR_MAIN_START - (I.X_TIMING_GEAR_CENTER - 10.0))

        # Crankpins 1..4
        pin_half = S.crankpin_width / 2.0
        for cyl_no, st in I.CYLINDERS.items():
            py, pz = st.crankpin_vec_yz
            with bd.BuildSketch(bd.Plane.YZ.offset(st.x - pin_half)):
                with bd.Locations((py, pz)):
                    bd.Circle(radius=r_pin)
            bd.extrude(amount=S.crankpin_width)

        # Forged crank cheeks (6 webs total: front, flying 1-2, 2-center, center-3, flying 3-4, rear)
        c1y, c1z = I.CYLINDERS[1].crankpin_vec_yz
        c2y, c2z = I.CYLINDERS[2].crankpin_vec_yz
        c3y, c3z = I.CYLINDERS[3].crankpin_vec_yz
        c4y, c4z = I.CYLINDERS[4].crankpin_vec_yz

        bd.add(_crank_cheek(I.X_CYL1 + pin_half, I.X_FRONT_MAIN_END, c1y, c1z, True))
        bd.add(_flying_cheek(I.X_CYL2 + pin_half, I.X_CYL1 - pin_half, c1y, c1z, c2y, c2z))
        bd.add(_crank_cheek(I.X_CENTER_MAIN_START, I.X_CYL2 - pin_half, c2y, c2z, True))
        bd.add(_crank_cheek(I.X_CYL3 + pin_half, I.X_CENTER_MAIN_END, c3y, c3z, True))
        bd.add(_flying_cheek(I.X_CYL4 + pin_half, I.X_CYL3 - pin_half, c3y, c3z, c4y, c4z))
        bd.add(_crank_cheek(I.X_REAR_MAIN_START, I.X_CYL4 - pin_half, c4y, c4z, True))

        # Hollow nose bore (constant-speed oil passage + STD-1211 expansion plug recess)
        with bd.BuildSketch(bd.Plane.YZ.offset(-70.0)):
            bd.Circle(radius=r_nose_bore)
        bd.extrude(amount=155.0, mode=bd.Mode.SUBTRACT)

        # Lightening bores straight through each crankpin & adjacent cheeks (seen in real photo!)
        for cyl_no, st in I.CYLINDERS.items():
            py, pz = st.crankpin_vec_yz
            with bd.BuildSketch(bd.Plane.YZ.offset(st.x - pin_half - 20.0)):
                with bd.Locations((py, pz)):
                    bd.Circle(radius=12.0)
            bd.extrude(amount=S.crankpin_width + 40.0, mode=bd.Mode.SUBTRACT)

        # Prop flange 6 bushing bores (60 deg spacing, No. 1 indexed at -Y / Cyl 1 TDC)
        bushing_pts = bolt_circle_points(r_bcd, 6, start_deg=180.0)
        with bd.BuildSketch(bd.Plane.YZ.offset(I.X_PROP_FLANGE_BACK - 2.0)):
            for by, bz in bushing_pts:
                with bd.Locations((by, bz)):
                    bd.Circle(radius=S.prop_bushing_od / 2.0)
        bd.extrude(amount=S.prop_flange_thickness + 4.0, mode=bd.Mode.SUBTRACT)

    crank_solid = label_shape(shaft_bp.part, "crankshaft_forging_75008", Palette.MACHINED_STEEL)

    # --- 2. Six Type-2 Propeller Flange Drive Bushings (72063 / 72064 / 72065) ---
    children: list[bd.Shape] = [crank_solid]
    bushing_pts = bolt_circle_points(r_bcd, 6, start_deg=180.0)
    # Per PC-303 Fig 5 (75012): Pos A (idx 0, Cyl 1 TDC) = 72065 indexed; B & E = 72064 short; C, D, F = 72063
    bushing_specs = [
        ("72065_indexed", S.prop_bushing_protrusion + 2.0, Palette.BEARING_BRONZE),
        ("72064_short", S.prop_bushing_protrusion - 3.0, Palette.FASTENER_BLACK),
        ("72063_std", S.prop_bushing_protrusion, Palette.FASTENER_BLACK),
        ("72063_std", S.prop_bushing_protrusion, Palette.FASTENER_BLACK),
        ("72064_short", S.prop_bushing_protrusion - 3.0, Palette.FASTENER_BLACK),
        ("72063_std", S.prop_bushing_protrusion, Palette.FASTENER_BLACK),
    ]
    for idx, ((by, bz), (tag, prot, col)) in enumerate(zip(bushing_pts, bushing_specs)):
        total_len = S.prop_flange_thickness + prot + 3.0
        with bd.BuildPart() as bush_bp:
            with bd.BuildSketch(bd.Plane.YZ.offset(I.X_PROP_FLANGE_BACK - 3.0)):
                with bd.Locations((by, bz)):
                    bd.Circle(radius=S.prop_bushing_od / 2.0)
                    bd.Circle(radius=S.prop_bushing_id / 2.0, mode=bd.Mode.SUBTRACT)
            bd.extrude(amount=total_len)
        children.append(label_shape(bush_bp.part, f"prop_flange_bushing_{idx + 1}_{tag}", col))

    # --- 3. Rear Crankshaft Timing Gear (P/N 61155) + Lockplate + Retaining Bolt ---
    gear = _spur_gear(I.X_TIMING_GEAR_CENTER, pitch_dia=66.0, thickness=14.0, teeth=26, bore_dia=26.0)
    children.append(label_shape(gear, "crankshaft_timing_gear_61155", Palette.FORGED_STEEL))

    bolt = hex_head(across_flats=12.7, height=7.0, chamfer_top=1.0)
    bolt = bolt.rotate(bd.Axis.Y, -90.0).moved(bd.Location((I.X_TIMING_GEAR_CENTER - 7.0, 0, 0)))
    children.append(label_shape(bolt, "crankshaft_gear_bolt_STD847", Palette.FASTENER_BLACK))

    return bd.Compound(label="io320_b1a_crankshaft_75012", children=children)


def build_crankshaft(crank_deg: float = 0.0) -> bd.Compound:
    """Return the crankshaft rotated to `crank_deg` (CW viewed from rear = +X axis)."""
    raw = build_crankshaft_raw()
    if abs(crank_deg) > 1e-6:
        # Clockwise viewed from rear (-X looking +X) is right-hand rotation about +X
        return raw.rotate(bd.Axis.X, -crank_deg)
    return raw


@model
def crankshaft():
    """Standalone Lycoming IO-320-B1A Crankshaft Assembly (P/N 75012)."""
    return build_crankshaft(0.0)


if __name__ == "__main__":
    crankshaft()
