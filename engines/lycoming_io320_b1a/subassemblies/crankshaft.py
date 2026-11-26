"""Lycoming IO-320-B1A Crankshaft Assembly (P/N 75012, Forging 75008).

High-fidelity organic aerospace CAD model grounded in PC-O-320-B1A Fig. 4,
PC-303 Fig. 5, SI-1098Q (Type-2 flange), and SSP-1776-5 Ref 500–501:
  - Smooth 2D-revolved front nose: front main journal -> sculpted oil-slinger
    shoulder -> generous R11.5 mm curved fillet sweep -> chamfered prop flange
    -> recessed circular annular front pocket -> hollow pilot boss with
    chamfered inner bore + recessed STD-1211 expansion plug.
  - Timing / indexing hole adjacent to Position #1 indexed bushing (72065) and
    beveled Type-2 drive bushings (72063 / 72064 / 72065).
  - Forged 3-station symmetric lofted counterweight cheeks & flying webs with
    authentic perimeter draft bevels, concave journal root fillets, crankpin
    lightening bores, and Ø5 mm radial oil-feed holes across all journals.
  - Rear crankshaft timing gear (P/N 61155, 24T / 70.667 mm PD from
    interfaces.py) with tapered involute-style teeth, lightening dish, raised
    hub collar, alignment dowel pin, tabbed fold-over lockplate (61156), and
    retaining hex bolt (STD-847).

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

_INV_SQRT2 = 1.0 / math.sqrt(2.0)


def _quarter_arc_mid(
    cx: float,
    cr: float,
    radius: float,
    mid_deg: float,
) -> tuple[float, float]:
    """Return a point on a circle (cx, cr, radius) at `mid_deg` for unambiguous ThreePointArc."""
    rad = math.radians(mid_deg)
    return (cx + radius * math.cos(rad), cr + radius * math.sin(rad))


def _build_front_nose_revolve() -> bd.Part:
    """Build the smooth revolved front main journal, oil-slinger shoulder,
    curved fillet sweep, propeller flange with recessed annular pocket, and
    chamfered hollow pilot bore as one silky-smooth revolved solid."""
    r_main = S.main_journal_dia / 2.0          # 30.1625 mm
    r_flange = S.prop_flange_od / 2.0          # 76.2 mm
    r_pilot = S.prop_flange_pilot_od / 2.0     # 28.575 mm
    r_nose_bore = S.prop_flange_bore_id / 2.0  # 25.4 mm

    x_fm_end = I.X_FRONT_MAIN_END              # -98.0 mm
    x_fb = I.X_PROP_FLANGE_BACK                # +55.142 mm
    x_ff = I.X_PROP_FLANGE_FRONT               # +62.0 mm
    x_pilot_end = x_ff + 14.0                  # +76.0 mm

    r_slinger = 39.2
    r_neck = 32.6
    r_fillet_flange = 11.5                     # Generous curved sweep into prop flange back
    r_fillet_slinger_back = 2.5
    r_fillet_slinger_front = 2.0
    r_fillet_pilot = 3.5

    x_pocket = x_ff - 1.8                      # 1.8 mm recessed circular annular front pocket
    x_fillet_start = x_fb - r_fillet_flange    # 43.642 mm
    r_fillet_end = r_neck + r_fillet_flange    # 44.1 mm (clears timing hole & bushings)

    # Profile sketched on Plane.XZ (local X = world +X, local Y = world +Z = radius R >= 0)
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                # 1. Rear face of front main journal & straight bearing surface
                bd.Polyline(
                    (x_fm_end, 0.0),
                    (x_fm_end, r_main),
                    (12.0, r_main),
                )
                # 2. Concave root fillet up to oil-slinger shoulder
                bd.ThreePointArc(
                    (12.0, r_main),
                    _quarter_arc_mid(12.0, r_main + r_fillet_slinger_back, r_fillet_slinger_back, -45.0),
                    (12.0 + r_fillet_slinger_back, r_main + r_fillet_slinger_back),
                )
                # 3. Sculpted oil-slinger collar with beveled edges
                bd.Polyline(
                    (14.5, r_main + r_fillet_slinger_back),
                    (14.5, r_slinger - 1.2),
                    (15.7, r_slinger),
                    (22.3, r_slinger),
                    (23.5, r_slinger - 1.2),
                    (23.5, r_neck + r_fillet_slinger_front),
                )
                # 4. Concave fillet down to forward neck
                bd.ThreePointArc(
                    (23.5, r_neck + r_fillet_slinger_front),
                    _quarter_arc_mid(23.5 + r_fillet_slinger_front, r_neck + r_fillet_slinger_front, r_fillet_slinger_front, -135.0),
                    (23.5 + r_fillet_slinger_front, r_neck),
                )
                bd.Line((25.5, r_neck), (x_fillet_start, r_neck))
                # 5. Generous curved fillet sweep (R = 11.5 mm) onto prop flange back face
                bd.ThreePointArc(
                    (x_fillet_start, r_neck),
                    _quarter_arc_mid(x_fillet_start, r_fillet_end, r_fillet_flange, -45.0),
                    (x_fb, r_fillet_end),
                )
                # 6. Prop flange back face, chamfered OD, raised perimeter lip & recessed annular pocket
                bd.Polyline(
                    (x_fb, r_fillet_end),
                    (x_fb, r_flange - 1.5),
                    (x_fb + 1.5, r_flange),
                    (x_ff - 1.5, r_flange),
                    (x_ff, r_flange - 1.5),
                    (x_ff, 72.2),
                    (x_pocket, 70.4),
                    (x_pocket, r_pilot + r_fillet_pilot),
                )
                # 7. Smooth concave fillet at base of central propeller pilot boss
                bd.ThreePointArc(
                    (x_pocket, r_pilot + r_fillet_pilot),
                    _quarter_arc_mid(x_pocket + r_fillet_pilot, r_pilot + r_fillet_pilot, r_fillet_pilot, -135.0),
                    (x_pocket + r_fillet_pilot, r_pilot),
                )
                # 8. Pilot boss OD, beveled nose lip, chamfered inner bore & internal oil passage
                bd.Polyline(
                    (x_pocket + r_fillet_pilot, r_pilot),
                    (x_pilot_end - 0.9, r_pilot),
                    (x_pilot_end, r_pilot - 0.9),
                    (x_pilot_end, r_nose_bore + 1.5),
                    (x_pilot_end - 1.5, r_nose_bore),
                    (-14.0, r_nose_bore),
                    (-18.0, 17.5),
                    (-72.0, 17.5),
                    (-78.0, 0.0),
                    (x_fm_end, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)
    return bp.part


def _build_expansion_plug_std1211() -> bd.Part:
    """Build the recessed cupped steel expansion plug (STD-1211, Fig 4 item 2) seated at X ≈ -10 mm."""
    r_plug = S.prop_flange_bore_id / 2.0 - 0.12  # 25.28 mm snug inside hollow nose bore
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (-12.2, 0.0),
                    (-12.2, r_plug - 3.0),
                    (-12.8, r_plug - 2.2),
                    (-12.8, r_plug),
                    (-9.8, r_plug),
                    (-9.2, r_plug - 0.8),
                    (-8.2, r_plug - 4.0),
                    (-8.0, 0.0),
                    (-12.2, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)
    return bp.part


def _build_drive_bushing(protrusion: float) -> bd.Part:
    """Build a revolved Type-2 prop flange drive bushing with smooth beveled ends."""
    r_out = S.prop_bushing_od / 2.0            # 9.525 mm
    r_in = S.prop_bushing_id / 2.0             # 5.556 mm
    x_back = I.X_PROP_FLANGE_BACK - 3.0
    x_front = I.X_PROP_FLANGE_FRONT + protrusion

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (x_back, r_in + 0.5),
                    (x_back + 0.5, r_in),
                    (x_front - 0.7, r_in),
                    (x_front, r_in + 0.7),
                    (x_front, r_out - 1.5),
                    (x_front - 1.5, r_out),
                    (x_back + 1.0, r_out),
                    (x_back, r_out - 1.0),
                    (x_back, r_in + 0.5),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)
    return bp.part


def _journal_fillet_collar(
    x_cheek_face: float,
    dir_x: float,
    r_journal: float,
    fillet_r: float = 2.4,
    y: float = 0.0,
    z: float = 0.0,
) -> bd.Part:
    """Build a concave revolved journal root fillet collar where a journal meets a cheek."""
    x_in = x_cheek_face - dir_x * 1.2
    x_out = x_cheek_face + dir_x * fillet_r
    r_in = r_journal - 1.5
    r_top = r_journal + fillet_r

    mid_x = x_out - dir_x * fillet_r * _INV_SQRT2
    mid_r = r_top - fillet_r * _INV_SQRT2

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (x_in, r_in),
                    (x_out, r_in),
                    (x_out, r_journal),
                )
                bd.ThreePointArc(
                    (x_out, r_journal),
                    (mid_x, mid_r),
                    (x_cheek_face, r_top),
                )
                bd.Polyline(
                    (x_cheek_face, r_top),
                    (x_in, r_top),
                    (x_in, r_in),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)
    part = bp.part
    if abs(y) > 1e-6 or abs(z) > 1e-6:
        part = part.moved(bd.Location((0.0, y, z)))
    return part


def _crank_cheek(
    x_start: float,
    x_end: float,
    pin_y: float,
    pin_z: float,
    include_counterweight: bool = True,
) -> bd.Part:
    """Build a sculpted 3-station symmetric lofted forged crank cheek spanning X in [min, max]
    with 0.5 mm axial overlap into adjacent journals and tapered forged perimeter drafts."""
    x_lo = min(x_start, x_end) - 0.5
    x_hi = max(x_start, x_end) + 0.5
    x_mid = 0.5 * (x_lo + x_hi)

    r_main_mid = S.main_journal_dia / 2.0 + 13.5   # ~43.7 mm shoulder at mid-plane
    r_main_end = S.main_journal_dia / 2.0 + 9.2    # ~39.4 mm drafted face shoulder
    r_pin_mid = S.crankpin_dia / 2.0 + 11.2        # ~38.2 mm boss around crankpin
    r_pin_end = S.crankpin_dia / 2.0 + 7.4         # ~34.4 mm drafted boss face

    throw = math.hypot(pin_y, pin_z)
    uy, uz = (pin_y / throw, pin_z / throw) if throw > 1e-6 else (-1.0, 0.0)

    stations = [
        (x_lo, r_main_end, r_pin_end, 31.5, 37.5),
        (x_mid, r_main_mid, r_pin_mid, 34.0, 43.0),
        (x_hi, r_main_end, r_pin_end, 31.5, 37.5),
    ]

    with bd.BuildPart() as bp:
        for xs, rm, rp, cw_off, cw_r in stations:
            with bd.BuildSketch(bd.Plane.YZ.offset(xs)):
                bd.Circle(radius=rm)
                with bd.Locations((pin_y, pin_z)):
                    bd.Circle(radius=rp)
                if include_counterweight:
                    with bd.Locations((-cw_off * uy, -cw_off * uz)):
                        bd.Circle(radius=cw_r)
                bd.make_hull()
        bd.loft(ruled=False)
    return bp.part


def _flying_cheek(
    x_start: float,
    x_end: float,
    pin1_y: float,
    pin1_z: float,
    pin2_y: float,
    pin2_z: float,
) -> bd.Part:
    """Build a sculpted 3-station symmetric lofted oblique flying web joining opposing crankpins."""
    x_lo = min(x_start, x_end) - 0.5
    x_hi = max(x_start, x_end) + 0.5
    x_mid = 0.5 * (x_lo + x_hi)

    r_pin_mid = S.crankpin_dia / 2.0 + 11.5
    r_pin_end = S.crankpin_dia / 2.0 + 7.6

    stations = [
        (x_lo, r_pin_end, 30.8),
        (x_mid, r_pin_mid, 35.5),
        (x_hi, r_pin_end, 30.8),
    ]

    with bd.BuildPart() as bp:
        for xs, rp, r_center in stations:
            with bd.BuildSketch(bd.Plane.YZ.offset(xs)):
                with bd.Locations((pin1_y, pin1_z)):
                    bd.Circle(radius=rp)
                with bd.Locations((pin2_y, pin2_z)):
                    bd.Circle(radius=rp)
                bd.Circle(radius=r_center)
                bd.make_hull()
        bd.loft(ruled=False)
    return bp.part


def _build_timing_gear_61155() -> bd.Part:
    """Build the sculpted Lycoming P/N 61155 rear crankshaft timing gear (Fig 4 item 8).

    Uses locked mesh constants from `interfaces.py`:
      - `I.CRANK_GEAR_TEETH` = 24
      - `I.CRANK_GEAR_PD`    = 70.667 mm
      - `I.GEAR_MODULE`      = 2.9444 mm
    Includes tapered involute-style teeth with beveled outer faces, recessed
    lightening dish, raised rear hub collar, alignment dowel bore, and
    anti-rotation lockplate notch.
    """
    teeth = I.CRANK_GEAR_TEETH
    pitch_dia = I.CRANK_GEAR_PD
    mod = I.GEAR_MODULE
    r_pitch = pitch_dia / 2.0                  # 35.333 mm
    r_root = r_pitch - 1.15 * mod              # 31.947 mm
    r_tip = r_pitch + 0.90 * mod               # 37.983 mm
    circ_pitch = math.pi * pitch_dia / teeth

    half_root = 0.30 * circ_pitch
    half_tip = 0.16 * circ_pitch

    gear_w = 15.0
    x_center = I.X_TIMING_GEAR_CENTER          # -449.0 mm
    x_rear = x_center - gear_w / 2.0           # -456.5 mm
    x_front = x_center + gear_w / 2.0          # -441.5 mm
    x_hub_rear = x_rear - 2.0                  # -458.5 mm raised central hub collar

    with bd.BuildPart() as bp:
        # 1. Toothed spur gear ring with tapered involute-style tooth flanks
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear)):
            bd.Circle(radius=r_root + 0.3)
            for i in range(teeth):
                ang = math.radians(i * (360.0 / teeth))
                ca, sa = math.cos(ang), math.sin(ang)
                ty, tz = -sa, ca
                r0 = r_root - 0.6
                pts = [
                    (r0 * ca - half_root * ty, r0 * sa - half_root * tz),
                    (r_tip * ca - half_tip * ty, r_tip * sa - half_tip * tz),
                    (r_tip * ca + half_tip * ty, r_tip * sa + half_tip * tz),
                    (r0 * ca + half_root * ty, r0 * sa + half_root * tz),
                ]
                bd.Polygon(*pts)
        bd.extrude(amount=gear_w)

        # 2. Chamfer outer tooth tips via clean revolved envelope intersection
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (x_rear, 0.0),
                    (x_rear, r_tip - 1.1),
                    (x_rear + 1.1, r_tip + 0.5),
                    (x_front - 1.1, r_tip + 0.5),
                    (x_front, r_tip - 1.1),
                    (x_front, 0.0),
                    (x_rear, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X, mode=bd.Mode.INTERSECT)

        # 3. Raised central hub collar on rear (-X) face with chamfered shoulder
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (x_hub_rear, 0.0),
                    (x_hub_rear, 19.6),
                    (x_hub_rear + 1.2, 21.0),
                    (x_rear + 1.0, 21.0),
                    (x_rear + 1.0, 0.0),
                    (x_hub_rear, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)

        # 4. Recessed lightening dish on rear (-X) face & shallow front relief
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (x_rear - 0.5, 21.6),
                    (x_rear - 0.5, 29.2),
                    (x_rear + 4.5, 27.8),
                    (x_rear + 4.5, 22.4),
                    (x_rear - 0.5, 21.6),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X, mode=bd.Mode.SUBTRACT)

        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (x_front + 0.5, 21.6),
                    (x_front + 0.5, 28.8),
                    (x_front - 2.2, 27.8),
                    (x_front - 2.2, 22.4),
                    (x_front + 0.5, 21.6),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X, mode=bd.Mode.SUBTRACT)

        # 5. Stepped crankshaft spigot pilot bore (front) + bolt clearance bore (through)
        with bd.BuildSketch(bd.Plane.YZ.offset(x_front - 13.0)):
            bd.Circle(radius=18.55)
        bd.extrude(amount=14.0, mode=bd.Mode.SUBTRACT)

        with bd.BuildSketch(bd.Plane.YZ.offset(x_hub_rear - 1.0)):
            bd.Circle(radius=5.5)
        bd.extrude(amount=gear_w + 5.0, mode=bd.Mode.SUBTRACT)

        # 6. Alignment dowel pin bore at (Y=+15.0, Z=0.0) clearly visible outside lockplate
        with bd.BuildSketch(bd.Plane.YZ.offset(x_hub_rear - 1.0)):
            with bd.Locations((15.0, 0.0)):
                bd.Circle(radius=2.35)
        bd.extrude(amount=gear_w + 5.0, mode=bd.Mode.SUBTRACT)

        # 7. Anti-rotation locating notch on bottom (-Z) of hub collar for lockplate 61156 tab
        with bd.BuildSketch(bd.Plane.YZ.offset(x_hub_rear - 0.5)):
            with bd.Locations((0.0, -19.5)):
                bd.Rectangle(6.0, 5.5)
        bd.extrude(amount=5.0, mode=bd.Mode.SUBTRACT)

    return bp.part


def _build_lockplate_61156() -> bd.Part:
    """Build the tabbed fold-over lockplate (P/N 61156, Fig 4 item 9) seated on gear 61155 hub."""
    x_hub_rear = I.X_TIMING_GEAR_CENTER - 7.5 - 2.0   # -458.5 mm
    plate_t = 1.8
    x_plate_rear = x_hub_rear - plate_t               # -460.3 mm

    with bd.BuildPart() as bp:
        # 1. Flat circular lockplate washer body + lower locating tab root
        with bd.BuildSketch(bd.Plane.YZ.offset(x_plate_rear)):
            bd.Circle(radius=12.2)
            with bd.Locations((0.0, -15.6)):
                bd.Rectangle(5.4, 8.6)
            bd.Circle(radius=5.4, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=plate_t)

        # 2. Forward-bent (-Z) anti-rotation locating tab engaging gear hub notch
        with bd.BuildSketch(bd.Plane.YZ.offset(x_plate_rear)):
            with bd.Locations((0.0, -19.0)):
                bd.Rectangle(5.4, 1.8)
        bd.extrude(amount=5.8)

        # 3. Rearward-bent (+Z) fold-over locking tab sitting flush against STD-847 hex bolt flat
        # Bolt across-flats = 12.7 mm -> flat sits at Z = +6.35 mm; tab inner face at Z = +6.55 mm
        with bd.BuildSketch(bd.Plane.YZ.offset(x_plate_rear - 6.2)):
            with bd.Locations((0.0, 7.45)):
                bd.Rectangle(6.8, 1.8)
        bd.extrude(amount=6.2 + plate_t)

    return bp.part


def _build_gear_bolt_std847() -> bd.Part:
    """Build the chamfered crankshaft gear retaining hex bolt (STD-847, Fig 4 item 10)."""
    x_plate_rear = I.X_TIMING_GEAR_CENTER - 7.5 - 2.0 - 1.8   # -460.3 mm
    head_h = 7.5
    af = 12.7

    # Rotate hex_head so flat faces sit at Z = ±(af / 2) matching lockplate fold-over tab
    head = hex_head(across_flats=af, height=head_h, chamfer_top=1.2)
    head = head.rotate(bd.Axis.Y, -90.0).rotate(bd.Axis.X, 30.0)
    head = head.moved(bd.Location((x_plate_rear, 0.0, 0.0)))

    with bd.BuildPart() as bp:
        bd.add(head)
        # Threaded shank extending forward into rear crankshaft bore
        with bd.BuildSketch(bd.Plane.YZ.offset(x_plate_rear)):
            bd.Circle(radius=4.85)
        bd.extrude(amount=22.0)

    return bp.part


def _drill_oil_hole(
    x: float,
    y_center: float,
    z_center: float,
    dir_y: float,
    dir_z: float,
    diameter: float = 5.0,
    depth: float = 16.0,
    start_radius: float = 30.0,
) -> bd.Part:
    """Create a radial cylindrical cutter for drilling an oil-feed hole on a journal or crankpin."""
    mag = math.hypot(dir_y, dir_z)
    uy, uz = dir_y / mag, dir_z / mag
    # Start slightly outside the journal surface and cut inward by `depth`
    p_start = (x, y_center + (start_radius + 2.0) * uy, z_center + (start_radius + 2.0) * uz)
    plane = bd.Plane(origin=p_start, z_dir=(-0.0, -uy, -uz))
    with bd.BuildPart() as bp:
        with bd.BuildSketch(plane):
            bd.Circle(radius=diameter / 2.0)
        bd.extrude(amount=depth + 2.0)
    return bp.part


@memo
def build_crankshaft_raw() -> bd.Compound:
    """Build the Lycoming IO-320-B1A crankshaft assembly at global crank_deg = 0."""
    r_main = S.main_journal_dia / 2.0          # 30.1625 mm
    r_pin = S.crankpin_dia / 2.0               # 26.9875 mm
    r_bcd = S.prop_flange_bcd / 2.0            # 60.325 mm
    pin_half = S.crankpin_width / 2.0          # 18.0 mm

    x_gear_front = I.X_TIMING_GEAR_CENTER + 7.5  # -441.5 mm

    # --- 1. Forged Crankshaft Body (revolved nose + journals + lofted cheeks + fillets + oil holes) ---
    with bd.BuildPart() as shaft_bp:
        # Smooth revolved front nose (front main -> oil slinger -> R11.5 fillet -> prop flange -> pilot)
        bd.add(_build_front_nose_revolve())

        # Center main journal
        with bd.BuildSketch(bd.Plane.YZ.offset(I.X_CENTER_MAIN_END)):
            bd.Circle(radius=r_main)
        bd.extrude(amount=I.X_CENTER_MAIN_START - I.X_CENTER_MAIN_END)

        # Rear main journal + stepped gear pilot spigot (revolved with chamfers)
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (I.X_REAR_MAIN_START, 0.0),
                    (I.X_REAR_MAIN_START, r_main),
                    (x_gear_front + 1.2, r_main),
                    (x_gear_front, r_main - 1.2),
                    (x_gear_front, 18.5),
                    (x_gear_front - 12.0, 18.5),
                    (x_gear_front - 13.0, 17.5),
                    (x_gear_front - 13.0, 0.0),
                    (I.X_REAR_MAIN_START, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)

        # Crankpins 1..4
        for cyl_no, st in I.CYLINDERS.items():
            py, pz = st.crankpin_vec_yz
            with bd.BuildSketch(bd.Plane.YZ.offset(st.x - pin_half)):
                with bd.Locations((py, pz)):
                    bd.Circle(radius=r_pin)
            bd.extrude(amount=S.crankpin_width)

        # Sculpted 3-station lofted forged crank cheeks (6 webs total)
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

        # Concave journal root fillet collars at every main & crankpin cheek junction
        bd.add(_journal_fillet_collar(I.X_FRONT_MAIN_END, +1.0, r_main, fillet_r=2.8))
        bd.add(_journal_fillet_collar(I.X_CENTER_MAIN_START, -1.0, r_main, fillet_r=2.8))
        bd.add(_journal_fillet_collar(I.X_CENTER_MAIN_END, +1.0, r_main, fillet_r=2.8))
        bd.add(_journal_fillet_collar(I.X_REAR_MAIN_START, -1.0, r_main, fillet_r=2.8))

        for cyl_no, st in I.CYLINDERS.items():
            py, pz = st.crankpin_vec_yz
            bd.add(_journal_fillet_collar(st.x + pin_half, -1.0, r_pin, fillet_r=1.8, y=py, z=pz))
            bd.add(_journal_fillet_collar(st.x - pin_half, +1.0, r_pin, fillet_r=1.8, y=py, z=pz))

        # Lightening bores straight through each crankpin & adjacent cheeks
        for cyl_no, st in I.CYLINDERS.items():
            py, pz = st.crankpin_vec_yz
            with bd.BuildSketch(bd.Plane.YZ.offset(st.x - pin_half - 20.0)):
                with bd.Locations((py, pz)):
                    bd.Circle(radius=12.0)
            bd.extrude(amount=S.crankpin_width + 40.0, mode=bd.Mode.SUBTRACT)

        # Radial Ø5 mm oil-feed holes in Front Main, Center Main, Rear Main, and all 4 Crankpins
        # Front main journal (governor transfer & main feed holes, clearly visible on both sides)
        for dy, dz in ((-0.866, 0.5), (0.866, -0.5)):
            bd.add(_drill_oil_hole(-28.0, 0.0, 0.0, dy, dz, 5.0, 14.0, r_main), mode=bd.Mode.SUBTRACT)
        bd.add(_drill_oil_hole(-72.0, 0.0, 0.0, -0.707, 0.707, 5.0, 16.0, r_main), mode=bd.Mode.SUBTRACT)

        # Center main journal
        for dy, dz in ((-0.707, 0.707), (0.707, -0.707)):
            bd.add(
                _drill_oil_hole(I.X_CENTER_MAIN_CENTER, 0.0, 0.0, dy, dz, 5.0, 18.0, r_main),
                mode=bd.Mode.SUBTRACT,
            )

        # Rear main journal
        for dy, dz in ((-0.707, 0.707), (0.707, -0.707)):
            bd.add(
                _drill_oil_hole(I.X_REAR_MAIN_CENTER, 0.0, 0.0, dy, dz, 5.0, 18.0, r_main),
                mode=bd.Mode.SUBTRACT,
            )

        # Crankpins 1..4 radial oil-feed holes into hollow crankpin bore (angled upward for visibility)
        for cyl_no, st in I.CYLINDERS.items():
            py, pz = st.crankpin_vec_yz
            throw = math.hypot(py, pz)
            uy, uz = py / throw, pz / throw
            # Drill on outward-upper shoulder (60 deg toward +Z) and opposite side
            bd.add(
                _drill_oil_hole(st.x, py, pz, 0.5 * uy, 0.866, 5.0, 16.0, r_pin),
                mode=bd.Mode.SUBTRACT,
            )

        # Prop flange 6 bushing bores (60 deg spacing, No. 1 indexed at -Y / Cyl 1 TDC)
        bushing_pts = bolt_circle_points(r_bcd, 6, start_deg=180.0)
        with bd.BuildSketch(bd.Plane.YZ.offset(I.X_PROP_FLANGE_BACK - 2.0)):
            for by, bz in bushing_pts:
                with bd.Locations((by, bz)):
                    bd.Circle(radius=S.prop_bushing_od / 2.0)
            # Small indexing / timing hole right beside Bushing #1 (72065, Fig 4 item 3 inset)
            with bd.Locations((-47.4, 0.0)):
                bd.Circle(radius=2.75)
        bd.extrude(amount=S.prop_flange_thickness + 4.0, mode=bd.Mode.SUBTRACT)

        # Rear bolt threaded bore & timing gear alignment dowel bore
        with bd.BuildSketch(bd.Plane.YZ.offset(x_gear_front - 14.0)):
            bd.Circle(radius=5.0)
            with bd.Locations((15.0, 0.0)):
                bd.Circle(radius=2.35)
        bd.extrude(amount=24.0, mode=bd.Mode.SUBTRACT)

    crank_solid = label_shape(shaft_bp.part, "crankshaft_forging_75008", Palette.MACHINED_STEEL)
    children: list[bd.Shape] = [crank_solid]

    # --- 2. Recessed STD-1211 Expansion Plug (Fig 4 item 2) inside hollow front nose ---
    plug = _build_expansion_plug_std1211()
    children.append(label_shape(plug, "crankshaft_expansion_plug_STD1211", Palette.FASTENER_CADMIUM))

    # --- 3. Six Type-2 Propeller Flange Drive Bushings (72063 / 72064 / 72065) ---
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
        bush = _build_drive_bushing(prot).moved(bd.Location((0.0, by, bz)))
        children.append(label_shape(bush, f"prop_flange_bushing_{idx + 1}_{tag}", col))

    # --- 4. Rear Crankshaft Timing Gear (P/N 61155) + Dowel Pin + Lockplate (61156) + Bolt (STD-847) ---
    gear = _build_timing_gear_61155()
    children.append(label_shape(gear, "crankshaft_timing_gear_61155", Palette.FORGED_STEEL))

    # Alignment dowel pin (Fig 4 item 6) engaging rear crankshaft face & timing gear hub
    with bd.BuildPart() as dowel_bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                x_d0 = I.X_TIMING_GEAR_CENTER - 9.8   # -458.8 mm (proud 0.3 mm on rear hub face)
                x_d1 = x_gear_front + 5.0             # -436.5 mm (seated in crankshaft rear)
                bd.Polyline(
                    (x_d0, 0.0),
                    (x_d0, 1.8),
                    (x_d0 + 0.5, 2.3),
                    (x_d1 - 0.5, 2.3),
                    (x_d1, 1.8),
                    (x_d1, 0.0),
                    (x_d0, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)
    dowel = dowel_bp.part.moved(bd.Location((0.0, 15.0, 0.0)))
    children.append(label_shape(dowel, "crankshaft_gear_dowel_pin", Palette.MACHINED_STEEL))

    lockplate = _build_lockplate_61156()
    children.append(label_shape(lockplate, "crankshaft_gear_lockplate_61156", Palette.FASTENER_CADMIUM))

    bolt = _build_gear_bolt_std847()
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
