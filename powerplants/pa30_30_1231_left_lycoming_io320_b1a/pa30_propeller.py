"""Piper PA-30 (serial 30-1231, left nacelle) Hartzell HC-E2YL-2BS / 7663-4 propeller and
two-piece Tiger Shark spinner (23815-00 / 23818-00 / 23819-03).

Stack, aft to forward, from Hartzell Manual 115N (pp. 2-16, 3-12, 3-18, 3-36, 3-63) and
Piper 753-646 Figs. 35/35A & 753-645 Fig. 8-2 (research/01):
  IO-320-B1A crank flange (+56.0 mm) -> 74414 starter ring-gear support (+63.08 mm)
  -> C-3317-228 O-ring -> D-2483 extended hub rear half (L-flange + 5 in integral extension,
     9.187 in to parting line at +296.43 mm) -> 2x A-2247-1 flange studs (short bushings B, E)
     + 4x B-6489-25 flange bolts (long bushings A, C, D, F)
  -> 4x A-2246-4 spacers + 23815-00 aft spinner bulkhead (mounted on 4x A-2433 hub bolts)
  -> 2x 7663-4 rotatable aluminum constant-speed blades (72 in dia, 12-78 deg @ 30 in)
  -> D-2483 hub front half + 6x A-2431 / 4x A-2433 hub clamping bolts
  -> B-2423-1 hydraulic feathering cylinder + A-2405-1 Lock Nut A + A-2404-1 low-pitch stop
     + Lock Nut B + A-625 Schrader air valve
  -> 23818-00 main spinner dome (14.55 in OD x 13.10 in) -> 23819-03 removable nose cap.

Everything is placed strictly from `engines.lycoming_io320_b1a.interfaces` (`X_PROP_FLANGE_FRONT`,
`PROP_FLANGE_BUSHINGS`, `CRANK_ROTATION_SIGN`); zero hardcoded mating coordinates.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_motion import with_motion
from core.part_roles import with_role
from engines.lycoming_io320_b1a import interfaces as I
from powerplants.geometry import styled
from powerplants.pa30_30_1231_left_lycoming_io320_b1a.spec import (
    PA30_BLADE_STATIONS,
    PA30_PROPELLER as P,
)

SYSTEM_TAG = "propeller"
EXPLODE_VECTOR = (480, 0, 0)

# Realistic aircraft finishes
PROP_BLADE_GRAY = "#40464d"        # Hartzell matte dark gray / black anodized face with metallic shank
PROP_TIP_YELLOW = "#e0b62b"        # Standard twin-engine warning tip cue (optional livery)
HUB_ALUMINUM = "#b8c0c8"           # Forged anodized aluminum D-2483 hub
CYLINDER_ALUMINUM = "#c6cdd4"      # Machined aluminum B-2423-1 cylinder dome
SPINNER_WHITE = "#edf1f4"          # Factory Piper Tiger Shark white painted spinner (23818-00 / 23819-03)
BULKHEAD_ALUMINUM = "#9da6ae"      # Raw / alodine aluminum 23815-00 rear bulkhead
STEEL_HARDWARE = "#636b73"         # Cadmium/steel bolts, nuts, studs
O_RING_RUBBER = "#22252a"          # C-3317-228 elastomer O-ring
BRASS_VALVE = "#c5a147"            # A-625 Schrader air-charge valve

# ---------------------------------------------------------------------------
# Derived axial stations (mm, IO-320-B1A engine frame), aft to forward
# ---------------------------------------------------------------------------
X_FLANGE_FRONT = I.X_PROP_FLANGE_FRONT                                              # +56.000
X_STACK_BASE = X_FLANGE_FRONT + P["ring_support_land_t"].value                      # +63.080
X_FLANGE_FWD = X_STACK_BASE + P["hub_flange_t"].value                               # +85.080
X_HUB_PARTING_LINE = X_STACK_BASE + P["hub_flange_to_parting_line"].value           # +296.430 (9.187 in)
X_HUB_BODY_AFT = X_HUB_PARTING_LINE - P["hub_half_depth"].value                     # +231.930
X_HUB_FWD = X_HUB_PARTING_LINE + P["hub_half_depth"].value                          # +360.930
X_AFT_BULKHEAD = X_HUB_PARTING_LINE - P["aft_bulkhead_offset_aft_of_parting"].value # +227.000
X_AFT_BULKHEAD_FWD = X_AFT_BULKHEAD + P["aft_bulkhead_t"].value                     # +229.400
X_DOME_BASE = X_AFT_BULKHEAD - P["dome_skirt_overlap_aft"].value                    # +223.000
X_DOME_FWD = X_DOME_BASE + P["spinner_dome_len"].value                              # +555.740 (13.10 in)
X_CAP_BASE = X_DOME_FWD + 0.25                                                      # +555.990 hairline seam
X_CAP_TIP = X_DOME_FWD + P["spinner_cap_len"].value                                 # +667.740 (total 17.51 in)
X_CYL_FWD = X_HUB_FWD + P["cylinder_len"].value                                     # +531.930
SPACER_GAP = 0.1  # modelling gap at each end of an A-2246-4 spacer
X_EAR_AFT = X_AFT_BULKHEAD_FWD + SPACER_GAP + P["bulkhead_spacer_len"].value + SPACER_GAP  # +245.600

PROP_RADIUS = P["prop_diameter"].value / 2.0
BOLT_RADIUS = P["bolt_circle"].value / 2.0
DOME_RADIUS = P["spinner_base_dia"].value / 2.0
SKIN = P["spinner_skin_t"].value
BLADE_CLOCK_DEG = P["blade_clock_deg"].value

# Exploded offsets along +X (mm) in Piper Fig. 8-2 / Fig. 35A teardown order. Every part moves in a
# straight line, explode * vector, so a part that sits ahead of another along +X must move at least as
# far, or the two pass through each other part-way (checked at intermediate poses by
# scripts/check_pa30_propeller.py, both directions, since reassembly is this path reversed).
# - A-2247-1 flange studs stay put: they are screwed into the crankshaft's short bushings B and E
#   (Piper 753-645 Fig. 8-2), and the L-flange slides forward off them.
# - The flange hardware sits on the L-flange's forward face inside the 5 in hub extension, between the
#   flange and the hub body flare (+217 mm). It moves forward with the rear hub plus a short lift
#   (washers +40 mm, castle nuts and bolt heads +80 mm), staying inside that pocket: on the real E-hub the
#   bolts and nuts are reached through the extension, not drawn out past the hub body.
# - The 23815-00 bulkhead, A-2246-4 spacers and A-2043 nuts sit radially outside the Ø92 mm neck, flare
#   and L-flange, which pass forward through the Ø174 mm bulkhead bore.
PART_EXPLODE_VECTORS: dict[str, tuple[float, float, float]] = {
    "C-3317-228": (0.0, 0.0, 0.0),
    "A-2247-1": (0.0, 0.0, 0.0),
    "B-6489-25": (320.0, 0.0, 0.0),
    "A-2482": (280.0, 0.0, 0.0),
    "B-6526-7": (280.0, 0.0, 0.0),
    "A-2498": (320.0, 0.0, 0.0),
    "A-2043": (115.0, 0.0, 0.0),
    "23815-00": (140.0, 0.0, 0.0),
    "A-2246-4": (195.0, 0.0, 0.0),
    "D-2483_Hub_Rear": (240.0, 0.0, 0.0),
    "7663-4_Blade": (360.0, 0.0, 0.0),
    "D-2483_Hub_Front": (460.0, 0.0, 0.0),
    "A-2431": (640.0, 0.0, 0.0),
    "A-2433": (640.0, 0.0, 0.0),
    "B-2423-1": (680.0, 0.0, 0.0),
    "A-2405-1": (740.0, 0.0, 0.0),
    "A-2404-1": (780.0, 0.0, 0.0),
    "23818-00": (1180.0, 0.0, 0.0),
    "A-2405-2": (1220.0, 0.0, 0.0),
    "A-625": (1250.0, 0.0, 0.0),
    "23819-03": (1330.0, 0.0, 0.0),
}


def explode_offset(label: str) -> tuple[float, float, float]:
    """Exploded offset for a part label (matched by part-number prefix)."""
    for prefix, vec in PART_EXPLODE_VECTORS.items():
        if label.startswith(prefix):
            return vec
    raise KeyError(label)


def spinner_outer_radius(x: float) -> float:
    """Continuous Tiger Shark ogive radius: DOME_RADIUS (184.785 mm) at X_DOME_BASE (+216.0 mm),
    falling to 0 at X_CAP_TIP (+660.74 mm)."""
    total = X_CAP_TIP - X_DOME_BASE
    t = max(0.0, min(1.0, (x - X_DOME_BASE) / total))
    if t >= 1.0:
        return 0.0
    # Smooth tangent-at-base ogive: R(X_DOME_FWD) = 70.92 mm (Ø141.84 mm matching 23819-03 cap base).
    return DOME_RADIUS * ((1.0 - t**1.35) ** 0.85)


def bushing_records() -> list[tuple[str, str, float, float, float, bool]]:
    """Return [(loc, part_no, y, z, x_front, is_short)] clocked to IO-320-B1A PROP_FLANGE_BUSHINGS."""
    out = []
    for b in I.PROP_FLANGE_BUSHINGS:
        a = math.radians(b.clock_cw_from_pin1_deg)
        y = -BOLT_RADIUS * math.cos(a)
        z = BOLT_RADIUS * math.sin(a)
        # Matches crankshaft._build_prop_flange_bushings: x_front = X_PROP_FLANGE_BACK + dim_b_len
        x_front = I.X_PROP_FLANGE_BACK + b.dim_b_len
        is_short = b.part_no == "72064-S"
        out.append((b.loc, b.part_no, y, z, x_front, is_short))
    return out


def _blade_axis_vec(clock_deg: float = BLADE_CLOCK_DEG) -> tuple[bd.Vector, bd.Vector]:
    """Return (blade_dir, tang_dir) in YZ plane for #1 blade clocked CW from -Y."""
    a = math.radians(clock_deg)
    blade_dir = bd.Vector(0.0, -math.cos(a), math.sin(a))
    # Positive crank rotation about +X moves (0, -cos a, sin a) toward (0, -sin a, -cos a).
    tang_dir = bd.Vector(0.0, -math.sin(a), -math.cos(a))
    return blade_dir, tang_dir


# Angles of the four A-2433 bulkhead bolts, measured from blade #1 (+/- 38 deg from the transverse axis).
BULKHEAD_BOLT_REL_DEG = (38.0, 142.0, 218.0, 322.0)


def _bulkhead_bolt_positions_yz() -> list[tuple[float, float]]:
    """Four A-2433 hub-bolt / A-2246-4 spacer stations carrying the 23815-00 aft bulkhead."""
    r = P["aft_bulkhead_bolt_bcd"].value / 2.0
    out = []
    # Four symmetric stations flanking the two blade sockets (+/- 38 deg from the transverse axis).
    for offset in BULKHEAD_BOLT_REL_DEG:
        a = math.radians(BLADE_CLOCK_DEG + offset)
        out.append((-r * math.cos(a), r * math.sin(a)))
    return out


def _hub_clamp_only_bolt_positions_yz() -> list[tuple[float, float]]:
    """Six A-2431 hub clamping bolts on the outer hub rim (hub_clamp_bolt_bcd), clear of cylinder flange and blade sockets."""
    r = P["hub_clamp_bolt_bcd"].value / 2.0
    out = []
    for angle_off in (52.0, 90.0, 128.0, 232.0, 270.0, 308.0):
        a = math.radians(BLADE_CLOCK_DEG + angle_off)
        out.append((-r * math.cos(a), r * math.sin(a)))
    return out


def spinner_rear_screw_rel_deg() -> list[float]:
    """Rear spinner screw angles from blade #1: a nutplate pair straddling each A-2433 station."""
    off = P["spinner_rear_screw_pair_offset_deg"].value
    out = sorted(a + s * off for a in BULKHEAD_BOLT_REL_DEG for s in (-1.0, 1.0))
    assert len(out) == int(P["spinner_rear_screw_count"].value)
    return out


def _rear_screw_holes() -> list[bd.Solid]:
    """Radial No. 8 screw holes through the 23818-00 skirt and the 23815-00 lip nutplates."""
    x = X_AFT_BULKHEAD + 6.0
    holes = []
    for rel in spinner_rear_screw_rel_deg():
        ang = math.radians(BLADE_CLOCK_DEG + rel)
        dy, dz = -math.cos(ang), math.sin(ang)
        holes.append(
            C.cyl_along(
                bd.Vector(x, dy * (DOME_RADIUS - 12.0), dz * (DOME_RADIUS - 12.0)),
                # Well past the skirt: with 8 mm the kernel left one hole out, without an error (check_pa30_propeller counts them).
                bd.Vector(x, dy * (DOME_RADIUS + 15.0), dz * (DOME_RADIUS + 15.0)),
                P["spinner_screw_hole_dia"].value,
            )
        )
    return holes


def _disc(x0: float, x1: float, dia: float) -> bd.Solid:
    return C.cyl_x(x0, x1, dia, 0.0, 0.0)


def _hex_prism_x(x0: float, x1: float, af: float, y: float = 0.0, z: float = 0.0) -> bd.Solid:
    r = af / math.sqrt(3.0)
    pts = [(r * math.cos(math.radians(60 * k)), r * math.sin(math.radians(60 * k))) for k in range(6)]
    plane = bd.Plane((x0, y, z), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))
    return bd.extrude(plane * bd.Face(bd.Wire.make_polygon(pts, close=True)), amount=x1 - x0)


# ---------------------------------------------------------------------------
# Hartzell D-2483 Extended Hub (two forged halves) & B-2423-1 Cylinder
# ---------------------------------------------------------------------------
@memo
def _l_flange_blank() -> bd.Solid:
    """Scalloped 6-lobe SAE No. 2 'L' flange (Hartzell 115N Fig. 3-9 APS6170)."""
    core = _disc(X_STACK_BASE, X_FLANGE_FWD, P["hub_flange_core_dia"].value)
    # Lobes centred on the bolt circle, sized so the scalloped envelope equals hub_flange_od.
    lobe_dia = P["hub_flange_od"].value - P["bolt_circle"].value
    lobes = [
        C.cyl_x(X_STACK_BASE, X_FLANGE_FWD, lobe_dia, y, z)
        for _, _, y, z, _, _ in bushing_records()
    ]
    return core.fuse(*lobes).clean()


def _one(shape) -> bd.Solid:
    solids = shape.solids()
    if len(solids) != 1:
        raise ValueError(f"Expected 1 solid, got {len(solids)}")
    return solids[0]


@memo
def _hub_rear_half() -> bd.Solid:
    """D-2483 rear half: L-flange + 5 in integral hub extension + rear split-hub forging."""
    flange = _l_flange_blank()
    neck_r = P["hub_neck_od"].value / 2.0
    body_r = P["hub_body_od"].value / 2.0
    # Smooth revolved barrel clearing the 4.75 in BCD L-flange washers/nuts and flaring forward to the split hub rim.
    barrel_pts = [
        (X_FLANGE_FWD - 2.0, neck_r),
        (X_HUB_BODY_AFT - 8.0, neck_r),
        (X_HUB_BODY_AFT + 12.0, body_r),
        (X_HUB_PARTING_LINE, body_r),
        (X_HUB_PARTING_LINE, 0.0),
        (X_FLANGE_FWD - 2.0, 0.0),
    ]
    barrel = bd.revolve(bd.Face(bd.Wire.make_polygon(barrel_pts, close=True)), axis=bd.Axis.X)

    # Opposing forged blade-retention arm barrels split along X = X_HUB_PARTING_LINE.
    b_dir, _ = _blade_axis_vec()
    half_span = P["hub_socket_span"].value / 2.0
    sock_od = P["hub_socket_od"].value
    arm = C.cyl_along(
        bd.Vector(X_HUB_PARTING_LINE, 0, 0) - b_dir * half_span,
        bd.Vector(X_HUB_PARTING_LINE, 0, 0) + b_dir * half_span,
        sock_od,
    )
    rear_clip = bd.Pos(X_HUB_PARTING_LINE - 120.0, 0, 0) * bd.Box(240.0, 320.0, 320.0)
    rear_arm = _one(arm.intersect(rear_clip))

    # Four forged bolt ears at the A-2433 aft-bulkhead mounting stations; their aft faces seat the
    # A-2246-4 spacers, so they sit bulkhead_spacer_len ahead of the 23815-00 bulkhead.
    ear_solids = [
        C.cyl_x(X_EAR_AFT, X_HUB_PARTING_LINE, P["hub_bolt_ear_dia"].value, y, z)
        for y, z in _bulkhead_bolt_positions_yz()
    ]
    for y, z in _bulkhead_bolt_positions_yz():
        ear_solids.append(
            _one(
                C.cyl_along(
                    bd.Vector(X_HUB_PARTING_LINE - 20.0, 0, 0),
                    bd.Vector(X_HUB_PARTING_LINE - 20.0, y, z),
                    24.0,
                ).intersect(rear_clip)
            )
        )

    hub = flange.fuse(barrel, rear_arm, *ear_solids).clean()

    # Cuts: hollow extension bore (pilot bore + A-2273 spring cavity), O-ring groove,
    # 6 L-flange bolt/stud holes, blade root bores, and 10 hub clamping bolt holes.
    cuts: list[bd.Solid] = [
        _disc(X_STACK_BASE - 1.0, X_HUB_BODY_AFT + 18.0, P["pilot_bore"].value),
        _disc(X_FLANGE_FWD + 4.0, X_HUB_BODY_AFT + 18.0, P["hub_neck_id"].value),
        # Recessed O-ring groove for C-3317-228 on aft flange face.
        _disc(X_STACK_BASE - 0.5, X_STACK_BASE + 3.2, 72.0).cut(_disc(X_STACK_BASE - 1.0, X_STACK_BASE + 4.0, 62.0)),
    ]
    for _, _, y, z, _, _ in bushing_records():
        cuts.append(C.cyl_x(X_STACK_BASE - 1.0, X_FLANGE_FWD + 2.0, P["bolt_hole_dia"].value, y, z))
    # The long drive bushings come through the ring support's web and seat in counterbores.
    for b, (_, _, y, z, tip, _) in zip(I.PROP_FLANGE_BUSHINGS, bushing_records()):
        if tip > X_STACK_BASE:
            cuts.append(C.cyl_x(X_STACK_BASE - 1.0, tip + 0.5, b.od + 0.2, y, z))
    # Blade root sockets (hub_socket_bore_dia clears the blade_shank_dia Y-shank by 2.0 mm per side).
    cuts.append(
        C.cyl_along(
            bd.Vector(X_HUB_PARTING_LINE, 0, 0) - b_dir * (half_span + 2.0),
            bd.Vector(X_HUB_PARTING_LINE, 0, 0) + b_dir * (half_span + 2.0),
            P["hub_socket_bore_dia"].value,
        )
    )
    clamp_hole = P["hub_clamp_bolt_dia"].value + 0.5
    for y, z in _bulkhead_bolt_positions_yz() + _hub_clamp_only_bolt_positions_yz():
        cuts.append(C.cyl_x(X_HUB_BODY_AFT - 5.0, X_HUB_PARTING_LINE + 2.0, clamp_hole, y, z))

    hub = hub.cut(*cuts)
    return _one(hub)


@memo
def _hub_front_half() -> bd.Solid:
    """D-2483 front half: split hub forging mating rear half at X_HUB_PARTING_LINE + cylinder boss."""
    body_r = P["hub_body_od"].value / 2.0
    cyl_boss_r = P["cylinder_od"].value / 2.0 + 3.5
    pts = [
        (X_HUB_PARTING_LINE + 0.05, 0.0),
        (X_HUB_PARTING_LINE + 0.05, body_r),
        (X_HUB_FWD - 12.0, body_r),
        (X_HUB_FWD - 12.0, cyl_boss_r),
        (X_HUB_FWD, cyl_boss_r),
        (X_HUB_FWD, 0.0),
    ]
    body = bd.revolve(bd.Face(bd.Wire.make_polygon(pts, close=True)), axis=bd.Axis.X)

    b_dir, _ = _blade_axis_vec()
    half_span = P["hub_socket_span"].value / 2.0
    sock_od = P["hub_socket_od"].value
    arm = C.cyl_along(
        bd.Vector(X_HUB_PARTING_LINE, 0, 0) - b_dir * half_span,
        bd.Vector(X_HUB_PARTING_LINE, 0, 0) + b_dir * half_span,
        sock_od,
    )
    fwd_clip = bd.Pos(X_HUB_PARTING_LINE + 120.05, 0, 0) * bd.Box(240.0, 320.0, 320.0)
    fwd_arm = _one(arm.intersect(fwd_clip))

    ear_solids = [
        C.cyl_x(X_HUB_PARTING_LINE + 0.05, X_HUB_FWD - 12.0, P["hub_bolt_ear_dia"].value, y, z)
        for y, z in _bulkhead_bolt_positions_yz()
    ]
    for y, z in _bulkhead_bolt_positions_yz():
        ear_solids.append(
            _one(
                C.cyl_along(
                    bd.Vector(X_HUB_PARTING_LINE + 20.0, 0, 0),
                    bd.Vector(X_HUB_PARTING_LINE + 20.0, y, z),
                    24.0,
                ).intersect(fwd_clip)
            )
        )

    hub = body.fuse(fwd_arm, *ear_solids).clean()
    cuts = [
        _disc(X_HUB_PARTING_LINE - 1.0, X_HUB_FWD + 2.0, 48.0),
        C.cyl_along(
            bd.Vector(X_HUB_PARTING_LINE, 0, 0) - b_dir * (half_span + 2.0),
            bd.Vector(X_HUB_PARTING_LINE, 0, 0) + b_dir * (half_span + 2.0),
            P["hub_socket_bore_dia"].value,
        ),
    ]
    clamp_hole = P["hub_clamp_bolt_dia"].value + 0.5
    for y, z in _bulkhead_bolt_positions_yz() + _hub_clamp_only_bolt_positions_yz():
        cuts.append(C.cyl_x(X_HUB_PARTING_LINE - 2.0, X_HUB_FWD + 5.0, clamp_hole, y, z))

    hub = hub.cut(*cuts)
    return _one(hub)


@memo
def _hydraulic_cylinder() -> bd.Solid:
    """B-2423-1 forward hydraulic feathering cylinder dome + threaded nose boss with stop-screw bore."""
    r_cyl = P["cylinder_od"].value / 2.0
    r_flange = r_cyl + 3.5
    r_boss = P["cylinder_nose_boss_dia"].value / 2.0
    x0 = X_HUB_FWD + 0.05
    x1 = X_CYL_FWD
    pts = [
        (x0, 0.0),
        (x0, r_flange),
        (x0 + 12.0, r_flange),
        (x0 + 14.0, r_cyl),
        (x1 - 24.0, r_cyl),
        (x1 - 12.0, r_cyl - 7.0),
        (x1 - 3.0, r_boss + 10.0),
        (x1, r_boss),
        (X_DOME_FWD - SKIN - 0.1, r_boss),
        (X_DOME_FWD - SKIN - 0.1, 11.4),  # Threaded bore receiving A-2404-1 low-pitch stop screw
        (x1 - 12.0, 11.4),
        (x1 - 12.0, 0.0),
    ]
    cyl = bd.revolve(bd.Face(bd.Wire.make_polygon(pts, close=True)), axis=bd.Axis.X)
    return cyl.solids()[0]


# ---------------------------------------------------------------------------
# 7663-4 Rotatable Constant-Speed Blades
# ---------------------------------------------------------------------------
def _airfoil(chord: float, t_ratio: float, camber: float, n: int = 16) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """Smooth NACA-4-style blade section split into upper (LE->TE) and lower (TE->LE) curves."""
    p = 0.4
    pts_u, pts_l = [], []
    for i in range(n + 1):
        beta = math.pi * i / n
        xc = 0.5 * (1.0 - math.cos(beta))
        yt = 5.0 * t_ratio * (
            0.2969 * math.sqrt(xc) - 0.1260 * xc - 0.3516 * xc**2 + 0.2843 * xc**3 - 0.1036 * xc**4
        )
        if xc < p:
            yc = camber / p**2 * (2.0 * p * xc - xc**2)
        else:
            yc = camber / (1.0 - p) ** 2 * ((1.0 - 2.0 * p) + 2.0 * p * xc - xc**2)
        pts_u.append((xc * chord, (yc + yt) * chord))
        pts_l.append((xc * chord, (yc - yt) * chord))
    # Close trailing edge cleanly so upper & lower splines share exact LE and TE endpoints.
    te_mid = (chord, 0.5 * (pts_u[-1][1] + pts_l[-1][1]))
    pts_u[-1] = te_mid
    pts_l[-1] = te_mid
    return pts_u, list(reversed(pts_l))


def _blade_twist_deg(r: float, pitch_at_ref_deg: float) -> float:
    """Helical twist distribution anchored exactly to `pitch_at_ref_deg` at R_ref = 30.0 in."""
    r_ref = P["pitch_ref_radius"].value
    base_low = P["pitch_low_deg"].value
    delta = pitch_at_ref_deg - base_low
    ref_pitch_dist = 2.0 * math.pi * r_ref * math.tan(math.radians(base_low))
    local_low = math.degrees(math.atan2(ref_pitch_dist, 2.0 * math.pi * max(r, 200.0)))
    return min(85.0, local_low + delta)


def _blade_section_wire(r: float, chord: float, t_ratio: float, camber: float, pitch_deg: float) -> bd.Wire:
    """Smooth 2-spline airfoil section of Blade 1 along +Z in blade-local coords."""
    beta = math.radians(_blade_twist_deg(r, pitch_deg))
    t_dir = bd.Vector(0.0, -1.0, 0.0)
    x_dir = bd.Vector(1.0, 0.0, 0.0)
    chord_dir = t_dir * math.cos(beta) + x_dir * math.sin(beta)
    face_dir = t_dir * -math.sin(beta) + x_dir * math.cos(beta)
    stack = P["blade_stack_chord_frac"].value
    origin = bd.Vector(X_HUB_PARTING_LINE, 0.0, r)
    pts_u, pts_l = _airfoil(chord, t_ratio, camber)
    w_u = [origin + chord_dir * (stack * chord - c) + face_dir * t for c, t in pts_u]
    w_l = [origin + chord_dir * (stack * chord - c) + face_dir * t for c, t in pts_l]
    return bd.Wire([bd.Edge.make_spline(w_u), bd.Edge.make_spline(w_l)])


@memo
def _blade_solid(pitch_deg: float) -> bd.Solid:
    """One 7663-4 aluminum constant-speed blade (Y-shank root + lofted twisted blade) along +Z."""
    shank = C.cyl_along(
        bd.Vector(X_HUB_PARTING_LINE, 0.0, P["blade_shank_r_inner"].value),
        bd.Vector(X_HUB_PARTING_LINE, 0.0, P["blade_shank_r_outer"].value),
        P["blade_shank_dia"].value,
    )
    sections = [_blade_section_wire(r, c, tr, cam, pitch_deg) for r, c, tr, cam in PA30_BLADE_STATIONS]
    foil = bd.Solid.make_loft(sections, ruled=False)
    blade = shank.fuse(foil).clean()
    return _one(blade)


# ---------------------------------------------------------------------------
# Two-Piece Piper Tiger Shark Spinner (23815-00 / 23818-00 / 23819-03)
# ---------------------------------------------------------------------------
@memo
def _aft_spinner_bulkhead() -> bd.Solid:
    """23815-00 annular rear bulkhead with conical spun lip clearing the 23818-00 ogive inner wall."""
    gap = P["aft_rim_gap"].value
    t = P["aft_bulkhead_t"].value
    r_bore = P["aft_bulkhead_bore_dia"].value / 2.0
    x_rim_aft = X_DOME_BASE + 0.8
    x_rim_fwd = X_AFT_BULKHEAD + P["aft_bulkhead_rim"].value
    r_aft = spinner_outer_radius(x_rim_aft) - SKIN - gap
    r_fwd = spinner_outer_radius(x_rim_fwd) - SKIN - gap
    # Revolved L-section (flat annular web + tapered outer lip) following the dome inner contour.
    pts = [
        (X_AFT_BULKHEAD, r_bore),
        (X_AFT_BULKHEAD, r_aft - t),
        (x_rim_aft, r_aft - t),
        (x_rim_aft, r_aft),
        (x_rim_fwd, r_fwd),
        (x_rim_fwd, r_fwd - t),
        (X_AFT_BULKHEAD_FWD, r_aft - t),
        (X_AFT_BULKHEAD_FWD, r_bore),
    ]
    bulkhead = bd.revolve(bd.Face(bd.Wire.make_polygon(pts, close=True)), axis=bd.Axis.X)
    bolt_hole = P["hub_clamp_bolt_dia"].value + 0.6
    cuts = [C.cyl_x(X_AFT_BULKHEAD - 2.0, X_AFT_BULKHEAD_FWD + 2.0, bolt_hole, y, z) for y, z in _bulkhead_bolt_positions_yz()]
    cuts += _rear_screw_holes()  # nutplate holes in the lip, matching the 23818-00 skirt screws
    return _one(bulkhead.cut(*cuts))


@memo
def _spinner_dome_23818() -> bd.Solid:
    """23818-00 main spinner shell: 14.55 in OD x 13.10 in, smooth NURBS ogive, arched blade cutouts."""
    n = 16
    fwd_x_in = X_DOME_FWD - SKIN
    r_bore = P["cylinder_nose_boss_dia"].value / 2.0 + 1.0
    xs_out = [X_DOME_BASE + (X_DOME_FWD - X_DOME_BASE) * i / n for i in range(n + 1)]
    outer_pts = [(x, spinner_outer_radius(x)) for x in xs_out]
    xs_in = [X_DOME_BASE + (fwd_x_in - X_DOME_BASE) * i / n for i in range(n + 1)]
    inner_pts = [(x, max(spinner_outer_radius(x) - SKIN, r_bore)) for x in reversed(xs_in)]
    with bd.BuildSketch(bd.Plane.XY) as sk:
        with bd.BuildLine():
            bd.Spline(outer_pts)
            bd.Line(outer_pts[-1], (X_DOME_FWD, r_bore))
            bd.Line((X_DOME_FWD, r_bore), (fwd_x_in, r_bore))
            bd.Line((fwd_x_in, r_bore), inner_pts[0])
            bd.Spline(inner_pts)
            bd.Line(inner_pts[-1], outer_pts[0])
        bd.make_face()
    shell = bd.revolve(sk.face(), axis=bd.Axis.X)

    # Cut the two wide arched blade cutouts open at the rear skirt (piper_23818-000_spinner_dome.jpg),
    # clocked to match `_blade_axis_vec(clock)` (rotation about +X from +Z is `90.0 - clock`).
    cut_w = P["blade_cutout_width"].value
    cut_fwd = P["blade_cutout_fwd_extent"].value
    x_arch = X_HUB_PARTING_LINE + cut_fwd - cut_w / 2.0
    cuts = []
    for k in range(2):
        clock = BLADE_CLOCK_DEG + 180.0 * k
        cyl_arch = C.cyl_along(
            bd.Vector(x_arch, 0.0, 90.0),
            bd.Vector(x_arch, 0.0, DOME_RADIUS + 40.0),
            cut_w,
        )
        slot_len = x_arch - (X_DOME_BASE - 15.0)
        aft_slot = (
            bd.Pos(X_DOME_BASE - 15.0 + slot_len / 2.0, 0.0, 90.0 + (DOME_RADIUS - 50.0) / 2.0)
            * bd.Box(slot_len, cut_w, DOME_RADIUS + 40.0)
        )
        cutout = cyl_arch.fuse(aft_slot).rotate(bd.Axis.X, 90.0 - clock)
        cuts.append(cutout)

    # Rear screw holes in the skirt, one nutplate pair straddling each A-2433 station
    # (spinner_rear_screw_count; piper_23815-000 / 23818-000 photos), all clear of the blade cutouts.
    cuts += _rear_screw_holes()

    dome = shell.cut(*cuts)
    return _one(dome)


@memo
def _spinner_nose_cap_23819() -> bd.Solid:
    """23819-03 removable pointed parabolic nose cap continuing the 23818-00 smooth ogive contour."""
    n = 14
    r_tip_hole = 3.2
    x_tip_in = X_CAP_TIP - SKIN
    xs_out = [X_CAP_BASE + (X_CAP_TIP - X_CAP_BASE) * i / n for i in range(n + 1)]
    outer_pts = [(x, max(spinner_outer_radius(x), r_tip_hole)) for x in xs_out]
    outer_pts[-1] = (X_CAP_TIP, r_tip_hole)
    # Build smooth inner spline ending cleanly at (x_tip_in, r_tip_hole).
    xs_in = [X_CAP_BASE + (x_tip_in - X_CAP_BASE) * i / n for i in range(n + 1)]
    inner_pts = [(x, max(spinner_outer_radius(x) - SKIN, r_tip_hole)) for x in reversed(xs_in)]
    inner_pts[0] = (x_tip_in, r_tip_hole)
    with bd.BuildSketch(bd.Plane.XY) as sk:
        with bd.BuildLine():
            bd.Spline(outer_pts)
            bd.Line(outer_pts[-1], inner_pts[0])
            bd.Spline(inner_pts)
            bd.Line(inner_pts[-1], outer_pts[0])
        bd.make_face()
    cap = bd.revolve(sk.face(), axis=bd.Axis.X)
    return cap.solids()[0]


# ---------------------------------------------------------------------------
# Fasteners & Cylinder Nose Hardware
# ---------------------------------------------------------------------------
def _flange_fasteners() -> list[bd.Solid]:
    """2x A-2247-1 studs (locs B, E) + 4x B-6489-25 bolts (locs A, C, D, F) + washers/nuts."""
    parts: list[bd.Solid] = []
    af = P["bolt_head_af"].value
    hh = P["bolt_head_h"].value
    w_od = P["washer_od"].value
    w_t = P["washer_t"].value
    shank_d = P["bolt_dia"].value
    thread_d = P["bolt_minor_dia"].value

    for loc, _part_no, y, z, x_bushing_front, is_short in bushing_records():
        if is_short:
            x_th_start = x_bushing_front - P["stud_thread_engagement_short"].value
            x_stud_tip = X_FLANGE_FWD + w_t + hh + 3.0
            thread = C.cyl_x(x_th_start, x_bushing_front, thread_d, y, z)
            shank = C.cyl_x(x_bushing_front, x_stud_tip, shank_d, y, z)
            parts.append(styled(thread.fuse(shank).clean(), f"A-2247-1_Flange_Stud_{loc}", STEEL_HARDWARE))
            washer = C.cyl_x(X_FLANGE_FWD + 0.05, X_FLANGE_FWD + w_t, w_od, y, z).cut(
                C.cyl_x(X_FLANGE_FWD, X_FLANGE_FWD + w_t + 0.5, shank_d + 0.3, y, z)
            )
            parts.append(styled(washer, f"A-2482_Stud_Washer_{loc}", STEEL_HARDWARE))
            nut = _hex_prism_x(X_FLANGE_FWD + w_t + 0.05, X_FLANGE_FWD + w_t + hh, af, y, z).cut(
                C.cyl_x(X_FLANGE_FWD + w_t, X_FLANGE_FWD + w_t + hh + 0.5, shank_d + 0.3, y, z)
            )
            parts.append(styled(nut, f"A-2498_Castle_Nut_{loc}", STEEL_HARDWARE))
        else:
            x_th_start = x_bushing_front - P["bolt_thread_engagement_long"].value
            washer = C.cyl_x(X_FLANGE_FWD + 0.05, X_FLANGE_FWD + w_t, w_od, y, z).cut(
                C.cyl_x(X_FLANGE_FWD, X_FLANGE_FWD + w_t + 0.5, shank_d + 0.3, y, z)
            )
            parts.append(styled(washer, f"B-6526-7_Bolt_Washer_{loc}", STEEL_HARDWARE))
            head = _hex_prism_x(X_FLANGE_FWD + w_t + 0.05, X_FLANGE_FWD + w_t + hh, af, y, z)
            shank = C.cyl_x(x_bushing_front, X_FLANGE_FWD + w_t + 0.05, shank_d, y, z)
            thread = C.cyl_x(x_th_start, x_bushing_front, thread_d, y, z)
            parts.append(styled(head.fuse(shank, thread).clean(), f"B-6489-25_Flange_Bolt_{loc}", STEEL_HARDWARE))
    return parts


def _hub_clamp_hardware() -> list[bd.Solid]:
    """4x A-2433 bulkhead-carrying hub bolts + A-2246-4 spacers + A-2043 nuts, and 6x A-2431 hub bolts."""
    parts: list[bd.Solid] = []
    d = P["hub_clamp_bolt_dia"].value
    af = P["hub_clamp_bolt_hex_af"].value
    hh = P["hub_clamp_bolt_head_h"].value

    # 4 longer A-2433 bolts pass from hub front face aft through hub ears, A-2246-4 spacers, and 23815-00 bulkhead.
    for i, (y, z) in enumerate(_bulkhead_bolt_positions_yz(), 1):
        x_head_aft = X_HUB_FWD - 11.8
        x_spacer_aft = X_AFT_BULKHEAD_FWD + SPACER_GAP
        x_spacer_fwd = x_spacer_aft + P["bulkhead_spacer_len"].value
        spacer = C.cyl_x(x_spacer_aft, x_spacer_fwd, P["bulkhead_spacer_od"].value, y, z).cut(
            C.cyl_x(x_spacer_aft - 1.0, x_spacer_fwd + 1.0, d + 0.4, y, z)
        )
        parts.append(styled(spacer, f"A-2246-4_Bulkhead_Spacer_{i}", BULKHEAD_ALUMINUM))
        head = _hex_prism_x(x_head_aft, x_head_aft + hh, af, y, z)
        shank = C.cyl_x(X_AFT_BULKHEAD - 10.0, x_head_aft, d, y, z)
        parts.append(styled(head.fuse(shank).clean(), f"A-2433_Hub_Bulkhead_Bolt_{i}", STEEL_HARDWARE))
        nut = _hex_prism_x(X_AFT_BULKHEAD - 8.5, X_AFT_BULKHEAD - 0.15, af, y, z).cut(
            C.cyl_x(X_AFT_BULKHEAD - 9.5, X_AFT_BULKHEAD, d + 0.3, y, z)
        )
        parts.append(styled(nut, f"A-2043_Bulkhead_Nut_{i}", STEEL_HARDWARE))

    # 6 shorter A-2431 hub clamping bolts seated on the outer hub clamping rim (clear of B-2423-1 cylinder).
    for i, (y, z) in enumerate(_hub_clamp_only_bolt_positions_yz(), 1):
        x_head_aft = X_HUB_FWD - 11.8
        x_aft_end = X_HUB_BODY_AFT + 5.0
        head = _hex_prism_x(x_head_aft, x_head_aft + hh, af, y, z)
        shank = C.cyl_x(x_aft_end, x_head_aft, d, y, z)
        parts.append(styled(head.fuse(shank).clean(), f"A-2431_Hub_Clamp_Bolt_{i}", STEEL_HARDWARE))
    return parts


def _cylinder_nose_hardware() -> list[bd.Solid]:
    """A-2405-1 stepped Lock Nut A, A-2404-1 low-pitch stop, Lock Nut B, and A-625 Schrader valve."""
    af = P["lock_nut_af"].value
    r_boss = P["cylinder_nose_boss_dia"].value / 2.0
    nut_a = _hex_prism_x(X_CYL_FWD + 2.0, X_DOME_FWD - SKIN - 0.2, af).cut(
        _disc(X_CYL_FWD + 1.0, X_DOME_FWD, 2.0 * r_boss + 0.4)
    )
    stop_screw = _disc(X_DOME_FWD - SKIN - 4.0, X_DOME_FWD + 12.0, 22.0)
    nut_b = _hex_prism_x(X_DOME_FWD + 0.15, X_DOME_FWD + 9.5, af - 6.0).cut(
        _disc(X_DOME_FWD, X_DOME_FWD + 10.5, 22.4)
    )
    valve = _disc(X_DOME_FWD + 12.05, X_DOME_FWD + 12.05 + P["air_valve_len"].value, P["air_valve_od"].value)
    return [
        with_role(styled(nut_a, "A-2405-1_Spinner_Lock_Nut_A", STEEL_HARDWARE), "spinner"),
        styled(stop_screw, "A-2404-1_Low_Pitch_Stop_Screw", STEEL_HARDWARE),
        with_role(styled(nut_b, "A-2405-2_Spinner_Lock_Nut_B", STEEL_HARDWARE), "spinner"),
        styled(valve, "A-625_Schrader_Air_Valve", BRASS_VALVE),
    ]


def _o_ring() -> bd.Solid:
    """C-3317-228 propeller-to-engine O-ring seated in the aft L-flange groove."""
    r_major = P["o_ring_mean_dia"].value / 2.0
    r_minor = P["o_ring_cs"].value / 2.0
    circle = bd.Plane((X_STACK_BASE + 1.6, r_major, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)) * bd.Circle(r_minor)
    return styled(bd.revolve(circle, axis=bd.Axis.X).solids()[0], "C-3317-228_Hub_O_Ring", O_RING_RUBBER)


def _bake_solid(solid: bd.Solid) -> bd.Solid:
    """Copy a solid with its location baked into B-Rep geometry so STEP export preserves distinct labels."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform

    geom = solid.wrapped.Located(bd.Location().wrapped)
    baked = BRepBuilderAPI_Transform(geom, solid.location.wrapped.Transformation(), True)
    return bd.Solid(baked.Shape())


# ---------------------------------------------------------------------------
# Assembly builder
# ---------------------------------------------------------------------------
def build_pa30_propeller(
    *,
    prop_deg: float = 0.0,
    blade_pitch_deg: float | None = None,
    explode: float = 0.0,
    include_spinner: bool = True,
) -> bd.Compound:
    """Build the PA-30 left-nacelle Hartzell HC-E2YL-2BS / 7663-4 propeller and Tiger Shark spinner.

    - `prop_deg`: rotation about +X in degrees (`CRANK_ROTATION_SIGN * prop_deg`, matching `build_crankshaft`).
    - `blade_pitch_deg`: collective blade pitch at the 30 in station (defaults to `pitch_cruise_deg` = 22.0 deg;
      supports `12.0` low pitch, `17.5` startlock, and `78.0` full-feathered).
    - `explode`: 0.0 assembled, 1.0 exploded along +X in Piper Fig. 8-2 / Fig. 35A teardown order.
    """
    pitch = P["pitch_cruise_deg"].value if blade_pitch_deg is None else float(blade_pitch_deg)
    base_blade = _blade_solid(round(pitch, 3))
    # Rotate blade from +Z into `_blade_axis_vec(BLADE_CLOCK_DEG)` (60 deg CW from -Y -> aligns with short bushings B & E).
    blade_1 = _bake_solid(base_blade.rotate(bd.Axis.X, 90.0 - BLADE_CLOCK_DEG))
    blade_2 = _bake_solid(base_blade.rotate(bd.Axis.X, 90.0 - BLADE_CLOCK_DEG + 180.0))

    parts: list[bd.Solid] = [
        _o_ring(),
        *_flange_fasteners(),
        styled(_hub_rear_half(), "D-2483_Hub_Rear_Half", HUB_ALUMINUM),
        styled(blade_1, "7663-4_Blade_1", PROP_BLADE_GRAY),
        styled(blade_2, "7663-4_Blade_2", PROP_BLADE_GRAY),
        styled(_hub_front_half(), "D-2483_Hub_Front_Half", HUB_ALUMINUM),
        *_hub_clamp_hardware(),
        styled(_hydraulic_cylinder(), "B-2423-1_Hydraulic_Cylinder", CYLINDER_ALUMINUM),
        *_cylinder_nose_hardware(),
    ]
    if include_spinner:
        parts.extend(
            [
                with_role(styled(_aft_spinner_bulkhead(), "23815-00_Spinner_Bulkhead_Aft", BULKHEAD_ALUMINUM), "spinner_bulkhead_aft"),
                with_role(styled(_spinner_dome_23818(), "23818-00_Spinner_Dome", SPINNER_WHITE), "spinner"),
                with_role(styled(_spinner_nose_cap_23819(), "23819-03_Spinner_Nose_Cap", SPINNER_WHITE), "spinner"),
            ]
        )

    if explode:
        shifted = []
        for p in parts:
            dx, dy, dz = explode_offset(p.label)
            shifted.append(styled(p.moved(bd.Pos(explode * dx, explode * dy, explode * dz)), p.label, p.color))
        parts = shifted

    if prop_deg:
        rot = bd.Rot(X=I.CRANK_ROTATION_SIGN * prop_deg)
        parts = [styled(p.moved(rot), p.label, p.color) for p in parts]

    return bd.Compound(label="PA30_HC_E2YL_2BS_Propeller_and_Spinner", children=with_motion(with_role(parts, "propeller"), "crank"))


@model
def pa30_propeller_and_spinner() -> bd.Compound:
    """Zero-argument `cad` entrypoint: assembled PA-30 Hartzell HC-E2YL-2BS & Tiger Shark spinner."""
    return build_pa30_propeller()


@model
def pa30_propeller_feathered() -> bd.Compound:
    """Zero-argument `cad` entrypoint: PA-30 Hartzell HC-E2YL-2BS at documented 78 deg feathered pitch."""
    return build_pa30_propeller(blade_pitch_deg=P["pitch_feather_deg"].value)


@model
def pa30_propeller_and_spinner_exploded() -> bd.Compound:
    """Zero-argument `cad` entrypoint: exploded along +X in Piper Fig. 8-2 / Fig. 35A teardown order."""
    return build_pa30_propeller(explode=1.0)


if __name__ == "__main__":
    pa30_propeller_and_spinner()
