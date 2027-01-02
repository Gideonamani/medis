"""Piper Comanche 250 (PA-24-250, 24-3081 to 24-3321, lookup 24-3307) Hartzell Propeller & Spinner.

Stack, aft to forward, from Piper IPC 752-464 Fig. 24A p. 3, SM 753-516 para 7A-17 & Fig. 7A-3,
FAA TCDS 1A15 item 3(a), and calibrated photographs A1/A6 (N8266P) and loose Photo 14 (N8107P):
  O-540-A1D5 bare crankshaft face (X = +51.0 mm)
  -> LW-16064 starter ring gear support web (+59.0 mm, part of engine)
  -> 16444-00 spinner adapter: a cone from LW-16064's rim to the strip under the spinner's edge
  -> B-1322 propeller hub shim (separate claim `hub_shim_t`, +59.0 to +61.0 mm)
  -> Hartzell HC-A2VK-1 steel hub + 6x 1/2-20 mounting bolts, pitch cylinder and piston, two guide rods with forks
  -> Two split blade clamps with their counterweights, two Hartzell V8433N-7 blades (77.0 in dia)
  -> 16443-00 spun-aluminum ogive spinner dome (352 mm base dia, 353 mm long, measured in photos 13 to 17)

The hub's own parts follow Hartzell's sectioned figure of this type (Manual 168, Fig. 3-1). Everything that shows on the
aircraft is checked on N8052P (photos 13 and 14): blade axis, clamp, lugs, cut-outs, tabs and screws.

The figure draws the clamp, its weight and the piston at the low pitch stop. Ours stand where the blade stands, so they are
turned on from there with it (F38); `at_pitch` moves them to any other blade angle.

All rotating parts are built in engine world coordinates on the crankshaft +X axis, tagged with
`with_motion(..., "crank")` and canonical `core.part_roles` roles so Step 5 can spin and explode them.
"""

from __future__ import annotations

import math

import build123d as bd
import numpy as np
from cad import model
from cad.build123d import memo
from scipy.interpolate import PchipInterpolator

from core import castings as C
from core.materials import Palette
from core.part_motion import with_motion
from core.part_roles import carry_role, with_role
from engines.lycoming_o540_a1d5 import interfaces as A1D5_I
from families.lycoming_parallel_valve.wide_deck.six_starter_ring import LW_16064
from powerplants.geometry import single_solid, styled
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_livery as LIVERY
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_cowl_surface import skin
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import (
    PA24_BLADE_STATIONS,
    PA24_PROPELLER as P,
)

SYSTEM_TAG = "propeller"

BLADE_ALUMINUM = "#bcc4cc"
HUB_STEEL = "#6d757e"
CLAMP_GRAY = "#8b9094"
ADAPTER_ALUM = "#b7bcc1"
SHIM_STEEL = "#7b838c"

# Axial stack along crankshaft +X (bare crank face is X_PROP_FLANGE_FRONT = +51.0 mm)
X_FLANGE_FRONT = float(A1D5_I.X_PROP_FLANGE_FRONT)
X_RING_SUPPORT_FRONT = X_FLANGE_FRONT + P["ring_support_land_t"].value
X_SHIM_AFT = X_RING_SUPPORT_FRONT + 0.15  # 0.15 mm CAD contact clearance against LW-16064
X_SHIM_FWD = X_SHIM_AFT + P["hub_shim_t"].value
X_HUB_AFT = X_SHIM_FWD + 0.10
X_HUB_BLADE_AXIS = X_HUB_AFT + P["hub_blade_axis_offset"].value
X_DOME_BASE = X_RING_SUPPORT_FRONT + 1.2
X_DOME_TIP = X_DOME_BASE + P["spinner_length"].value
X_SUPPORT_RIM = X_FLANGE_FRONT + 0.02 + max(x for x, r in LW_16064.outside if r > 100.0)  # front of the rim, beside the ring gear

PROP_RADIUS = 0.5 * P["prop_diameter"].value
BOLT_RADIUS = 0.5 * P["bolt_circle"].value
DOME_RADIUS = 0.5 * P["spinner_base_dia"].value
SKIN_T = P["spinner_skin_t"].value
BUSHING_RADIAL_GAP = 0.35
BUSHING_END_GAP = 0.60
AHEAD, ACROSS = bd.Axis.X.direction, bd.Axis.Y.direction  # in one blade's own frame, whose Z runs out along the blade
LINK_X = 6.0  # the pin under each clamp, ahead of the blade axis at the low pitch stop (Hartzell Manual 168 Fig. 3-1)
ANGLE_STATION = 30.0 * 25.4  # blade angles are quoted at the 30 in station
BUILT_ANGLE = float(np.interp(ANGLE_STATION / PROP_RADIUS, [s[0] for s in PA24_BLADE_STATIONS], [s[3] for s in PA24_BLADE_STATIONS])) + P["blade_pitch_offset_deg"].value
TURNS_WITH_BLADE = ("V8433N_7_Propeller_Blade_{0}", "Livery_Blade_{0}_", "Blade_Clamp_{0}", "Blade_Counterweight_{0}")
SLIDES = ("Pitch_Piston", "Pitch_Guide_Rod_", "Pitch_Fork_")


def _clocks() -> tuple[float, float]:
    return P["blade_clock_deg"].value, P["blade_clock_deg"].value + 180.0


def _bolt_positions_yz() -> list[tuple[float, float]]:
    """6x 1/2-20 mounting bolt centers (Y, Z) clocked identically to O-540-A1D5 `PROP_FLANGE_BUSHINGS`."""
    out: list[tuple[float, float]] = []
    for bushing in A1D5_I.PROP_FLANGE_BUSHINGS:
        a = math.radians(bushing.clock_cw_from_pin1_deg)
        out.append((-BOLT_RADIUS * math.cos(a), BOLT_RADIUS * math.sin(a)))
    return out


def spinner_radius_at(x_world: float) -> float:
    """Outer radius (mm) of the 16443-00 spinner dome at engine-world X."""
    length = P["spinner_length"].value
    t = min(max((x_world - X_DOME_BASE) / max(length, 1.0), 0.0), 1.0)
    return DOME_RADIUS * (1.0 - t ** P["spinner_fullness"].value) ** P["spinner_bluntness"].value


def _bushing_clearances(x0: float) -> list[bd.Solid]:
    """Counterbore tools clearing the six O-540-A1D5 crankshaft drive bushings protruding past LW-16064."""
    tools: list[bd.Solid] = []
    for bushing, (y, z) in zip(A1D5_I.PROP_FLANGE_BUSHINGS, _bolt_positions_yz(), strict=True):
        tip = float(A1D5_I.X_PROP_FLANGE_BACK) + float(bushing.dim_b_len)
        if tip + BUSHING_END_GAP > x0:
            tools.append(C.cyl_x(x0 - 1.0, tip + BUSHING_END_GAP, float(bushing.od) + 2.0 * BUSHING_RADIAL_GAP, y, z))
    return tools


def _build_hub_shim() -> bd.Solid:
    """Hartzell B-1322 shim seated between starter ring support LW-16064 and HC-A2VK-1 hub (SM para 7A-17e)."""
    outer = C.cyl_x(X_SHIM_AFT, X_SHIM_FWD, P["hub_flange_od"].value - 4.0)
    part = outer.cut(C.cyl_x(X_SHIM_AFT - 1.0, X_SHIM_FWD + 1.0, P["pilot_bore"].value))
    for tool in _bushing_clearances(X_SHIM_AFT):
        part = part.cut(tool)
    for y, z in _bolt_positions_yz():
        part = part.cut(C.cyl_x(X_SHIM_AFT - 1.0, X_SHIM_FWD + 1.0, P["bolt_hole_dia"].value, y, z))
    return with_role(
        styled(single_solid(part, "B-1322 shim"), "B_1322_Propeller_Hub_Shim", SHIM_STEEL),
        "propeller_spacer",
    )


def _at_blade(clock_deg: float) -> bd.Location:
    """Frame of one blade on the crankshaft axis: X ahead, Z out along the blade."""
    a = math.radians(clock_deg)
    return bd.Plane((X_HUB_BLADE_AXIS, 0, 0), x_dir=AHEAD, z_dir=(0, math.cos(a), math.sin(a))).location


def _past_stop(blade_angle_deg: float) -> float:
    """How far a blade is turned from its low pitch stop, where Hartzell's figure draws the clamp, the weight and the piston."""
    return blade_angle_deg - P["blade_angle_low_deg"].value


def _slide(blade_angle_deg: float) -> float:
    """Where the piston, rods and forks stand, ahead of their place at the low pitch stop: they follow the pin under each clamp."""
    a = math.radians(_past_stop(blade_angle_deg))
    return LINK_X * math.cos(a) - P["rod_side"].value * math.sin(a) - LINK_X


def _turned(clock: float, deg: float) -> bd.Location:
    """Frame of one blade, turned about the blade toward coarse pitch: the leading edge goes forward."""
    return _at_blade(clock) * bd.Location((0, 0, 0), (0, 0, deg))


def at_pitch(part: bd.Solid, blade_angle_deg: float) -> bd.Solid:
    """A built propeller part, moved to where it stands at another blade angle (degrees at the 30 in station)."""
    for i, clock in enumerate(_clocks(), 1):
        if part.label.startswith(tuple(name.format(i) for name in TURNS_WITH_BLADE)):
            move = _turned(clock, blade_angle_deg - BUILT_ANGLE) * _at_blade(clock).inverse()
            break
    else:
        if not part.label.startswith(SLIDES):
            return part
        move = bd.Location((_slide(blade_angle_deg) - _slide(BUILT_ANGLE), 0, 0))
    return carry_role(part, styled(part.moved(move), part.label, part.color))


def _across(x: float, z: float, half: float, dia: float) -> bd.Solid:
    """Cylinder across a clamp's split."""
    return C.cyl_along((x, -half, z), (x, half, z), dia)


def _box(x: tuple[float, float], y: tuple[float, float], z: tuple[float, float]) -> bd.Solid:
    return bd.Solid.make_box(x[1] - x[0], y[1] - y[0], z[1] - z[0]).moved(bd.Location((x[0], y[0], z[0])))


def _hex(x: float, z: float, y0: float, y1: float, af: float) -> bd.Solid:
    face = bd.Plane((x, y0, z), x_dir=AHEAD, z_dir=ACROSS) * bd.RegularPolygon(af / math.sqrt(3.0), 6, rotation=30)
    return bd.extrude(face, y1 - y0, dir=ACROSS).solid()


def _build_hub() -> bd.Solid:
    """Hartzell HC-A2VK-1 steel hub: flange, bored body and an arm with a bearing shoulder for each blade."""
    flange_fwd = X_HUB_AFT + P["hub_flange_t"].value + P["hub_seat_extra"].value
    parts = [
        C.cyl_x(X_HUB_AFT, flange_fwd, P["hub_flange_od"].value),
        C.cyl_x(X_HUB_AFT, X_HUB_BLADE_AXIS + P["hub_front"].value, P["hub_neck_od"].value),
    ]
    for clock in _clocks():
        arm = C.cyl_along((0, 0, 0), (0, 0, P["hub_race_r0"].value + 1.0), P["hub_arm_od"].value).fuse(
            C.cyl_along((0, 0, P["hub_race_r0"].value), (0, 0, P["hub_race_r1"].value), P["hub_race_od"].value)
        )
        parts.append(arm.moved(_at_blade(clock)))
    hub = C.fuse_all(parts)
    hub = hub.cut(C.cyl_x(X_HUB_AFT - 2.0, X_HUB_BLADE_AXIS + P["hub_front"].value + 2.0, P["pilot_bore"].value))
    for tool in _bushing_clearances(X_HUB_AFT):
        hub = hub.cut(tool)
    for y, z in _bolt_positions_yz():
        hub = hub.cut(C.cyl_x(X_HUB_AFT - 2.0, flange_fwd + 1.0, P["bolt_hole_dia"].value, y, z))
    return with_role(
        styled(single_solid(hub, "HC-A2VK-1 hub"), "HC_A2VK_1_Propeller_Hub", HUB_STEEL),
        "propeller",
    )


def _rod_yz(clock: float) -> tuple[float, float]:
    q = _at_blade(clock) * bd.Location((0, P["rod_side"].value, P["rod_out"].value))
    return q.position.Y, q.position.Z


def _build_pitch_change() -> list[bd.Solid]:
    """What turns the blades: fixed cylinder, sliding piston, and for each blade a guide rod with its fork."""
    x0, od = X_HUB_BLADE_AXIS, P["jack_od"].value
    x_aft = x0 + P["hub_front"].value + 0.2
    jack = C.cyl_x(x_aft, x0 + P["jack_front"].value, od)
    jack = jack.cut(C.cyl_x(x_aft + 5.0, x0 + P["jack_front"].value + 1.0, P["jack_bore"].value))
    jack = jack.cut(C.cyl_x(x_aft - 1.0, x_aft + 6.0, P["pilot_bore"].value))

    aft, step, front = (x0 + P[k].value for k in ("piston_aft", "piston_step", "piston_front"))
    r_nose, r_in = 0.5 * P["piston_nose_od"].value, 0.5 * od + 0.4
    piston = C.cyl_x(aft, step, P["piston_od"].value)
    piston = C.fuse_all([piston, *(C.cyl_x(aft, step, 1.45 * P["rod_dia"].value, *_rod_yz(c)) for c in _clocks())])
    # The nose is a flat dish: a plain turned edge up to a low crown
    piston = piston.fuse(C.revolve_x([(step - 0.5, 0), (step - 0.5, r_nose), (front - 11.0, r_nose), (front - 6.0, 0.86 * r_nose), (front - 1.5, 0.45 * r_nose), (front, 0)]))
    piston = piston.cut(C.revolve_x([(aft - 1.0, 0), (aft - 1.0, r_in), (front - 16.0, r_in), (front - 11.0, 0.8 * r_in), (front - 6.0, 0)]))
    parts = [(jack, "Pitch_Cylinder", HUB_STEEL)]
    rod_front, d = aft + 22.0, P["rod_dia"].value
    for i, clock in enumerate(_clocks(), 1):
        y, z = _rod_yz(clock)
        piston = piston.cut(C.cyl_x(aft - 1.0, rod_front + 0.5, d + 0.2, y, z))
        parts.append((C.cyl_x(x0 + P["rod_aft"].value, rod_front, d, y, z), f"Pitch_Guide_Rod_{i}", Palette.POLISHED_STEEL))
        side, out = P["rod_side"].value, P["rod_out"].value
        fork = _box((-6.8, 23.6), (side - 8.4, side + 8.0), (15.0, 45.5)).fuse(C.cyl_along((-14.7, side, out), (26.7, side, out), 15.7))
        fork = fork.cut(C.cyl_along((-20, side, out), (30, side, out), d + 0.2))
        fork = fork.cut(_box((LINK_X - 7.5, LINK_X + 7.5), (side - 4.8, side + 4.8), (out + 8.0, 46.0)))
        parts.append((fork.moved(_at_blade(clock)), f"Pitch_Fork_{i}", HUB_STEEL))
    collar = C.cyl_x(x0 - 59.5, x0 - 32.0, 90.0)
    collar = C.fuse_all([collar, *(C.cyl_x(x0 - 59.5, x0 - 32.0, 27.0, *_rod_yz(c)) for c in _clocks())])
    collar = collar.cut(C.cyl_x(x0 - 61.0, x0 - 30.0, P["hub_neck_od"].value + 0.3))
    for clock in _clocks():
        collar = collar.cut(C.cyl_x(x0 - 61.0, x0 - 30.0, d + 0.3, *_rod_yz(clock)))
        collar = collar.cut(C.cyl_along((0, 0, 0), (0, 0, P["hub_race_r0"].value), P["hub_arm_od"].value + 1.0).moved(_at_blade(clock)))
    parts.append((collar, "Pitch_Guide_Collar", HUB_STEEL))
    parts.append((piston, "Pitch_Piston", Palette.MACHINED_ALUMINUM))
    slid = bd.Location((_slide(BUILT_ANGLE), 0, 0))
    return [with_role(styled(single_solid(p.moved(slid) if n.startswith(SLIDES) else p, n), n, colour), "propeller") for p, n, colour in parts]


def _build_clamp(index: int, clock: float) -> list[bd.Solid]:
    """One blade clamp: two halves split along the blade, four bolts, and the counterweight on the nut side's half.

    Built with the lugs along X and the bolts along Y, then turned round the blade by `clamp_split_deg`.
    """
    r0, r1, r = P["clamp_r0"].value, P["clamp_r1"].value, 0.5 * P["clamp_od"].value
    lug_x, lug_z, lug_d, half = P["lug_side"].value, P["lug_r"].value, P["lug_dia"].value, 0.5 * P["lug_len"].value
    in_x, in_z = P["clamp_inner_side"].value, P["clamp_inner_r"].value
    turn = bd.Location((0, 0, 0), (0, 0, -P["clamp_split_deg"].value))

    solid = [C.cyl_along((0, 0, r0), (0, 0, r1), 2.0 * r)]
    for s in (1, -1):
        solid.append(_across(s * lug_x, lug_z, half, lug_d))
        x = sorted((s * (r - 14.0), s * lug_x))
        solid.append(_box((x[0], x[1]), (-half, half), (lug_z - 0.5 * lug_d, r1)))
    w0, w1 = P["weight_side"].value, P["weight_side"].value + P["weight_thick"].value
    arm = _box((22.0, P["weight_slug_aft"].value), (w0, w1), (r0, P["weight_r1"].value))
    solid.append(arm.moved(turn.inverse()))
    body = C.fuse_all(solid)
    bore, mouth = 0.5 * P["clamp_bore"].value, 0.5 * P["blade_shank_dia"].value + 0.8
    race = P["hub_race_r0"].value - 0.5
    cavity = bd.Face(bd.Wire(bd.Polyline(*[(q[0], 0.0, q[1]) for q in (
        (0, r0 - 1), (0.5 * P["hub_arm_od"].value + 1.3, r0 - 1), (0.5 * P["hub_arm_od"].value + 1.3, race), (bore, race),
        (bore, r1 - 6.0), (mouth, r1), (mouth, r1 + 1), (0, r1 + 1),
    )], close=True).edges()))
    body = body.cut(bd.Solid.revolve(cavity, 360.0, bd.Axis.Z))
    d_out, d_in = P["clamp_bolt_dia"].value, P["clamp_inner_bolt_dia"].value
    seat = 19.0  # flat seats for the inner bolts' head and nut, sunk into the round clamp
    for s in (1, -1):
        body = body.cut(_across(s * lug_x, lug_z, half + 5.0, d_out + 0.3))
        body = body.cut(_across(s * in_x, in_z, 60.0, d_in + 0.3))
        for y in ((half, half + 14.0), (-half - 14.0, -half)):  # room for the head and nut beside the round clamp
            body = body.cut(C.cyl_along((s * lug_x, y[0], lug_z), (s * lug_x, y[1], lug_z), 17.4))
        for y in ((seat, 60.0), (-60.0, -seat)):
            body = body.cut(C.cyl_along((s * in_x, y[0], in_z), (s * in_x, y[1], in_z), 17.0))
        for y in (-10.8, 10.8):  # two small tapped holes in each lug's face, for balance plates
            body = body.cut(C.cyl_along((s * 55.5, y, r1 - 7.0), (s * 55.5, y, r1 + 1.0), 3.4))
    gap = 0.5 * P["clamp_gap"].value
    out: list[tuple[bd.Shape, str, str]] = []
    for name, other in (("A", (-130.0, gap)), ("B", (-gap, 130.0))):
        part = single_solid(body.cut(_box((-140.0, 140.0), other, (0.0, 170.0))), f"clamp half {name}")
        if name == "A":  # the pin that the fork moves stands under this half
            q = (turn.inverse() * bd.Location((LINK_X, P["rod_side"].value, 0))).position
            part = part.fuse(C.cyl_along((q.X, q.Y, P["rod_out"].value + 9.0), (q.X, q.Y, r0 + 6.0), 8.0))
        out.append((part, f"Blade_Clamp_{index}{name}", CLAMP_GRAY))
    n = 0
    for x, z, dia, face, af in ((lug_x, lug_z, d_out, half, 14.3), (-lug_x, lug_z, d_out, half, 14.3), (in_x, in_z, d_in, seat, 12.7), (-in_x, in_z, d_in, seat, 12.7)):
        n += 1
        end = 0.62 * dia + 1.4 if face == seat else 0.95 * dia + 2.5  # thin nuts inside, tall ones with a cotter pin outside
        bolt = C.cyl_along((x, -face - 2.0, z), (x, face + end + 2.0, z), dia).fuse(_hex(x, z, -face - 0.1 - 0.62 * dia, -face - 0.1, af))
        nut = _hex(x, z, face + 0.1, face + end, af).cut(C.cyl_along((x, face - 1.0, z), (x, face + end + 1.0, z), dia + 0.1))
        out.append((bolt, f"Blade_Clamp_{index}_Bolt_{n}", Palette.FASTENER_CADMIUM))
        out.append((nut, f"Blade_Clamp_{index}_Nut_{n}", Palette.FASTENER_CADMIUM))
    slug = _box((P["weight_slug_aft"].value + 0.2, P["weight_front"].value), (w0, w1), (r0 - 5.0, P["weight_r1"].value))
    slug = bd.chamfer(slug.edges().filter_by(bd.Axis.Y).sort_by(bd.Axis.X)[-2:], 7.0).solid()
    for x in (P["weight_slug_aft"].value + 7.0, P["weight_front"].value - 9.0):  # two socket screws hold the weight on
        slug = slug.cut(C.cyl_along((x, w1 - 5.0, r0 + 9.0), (x, w1 + 1.0, r0 + 9.0), 8.0))
    out.append((slug.moved(turn.inverse()), f"Blade_Counterweight_{index}", CLAMP_GRAY))
    where = _turned(clock, _past_stop(BUILT_ANGLE)) * turn
    return [with_role(styled(single_solid(p.moved(where), n), n, colour), "propeller") for p, n, colour in out]


def _blade_rows(blade_angle_deg: float) -> np.ndarray:
    """Sections of one V8433N-7 blade from the hub clamp to the tip: a round shank flowing into a rounded-edge airfoil."""
    share, chord, thick, twist = (np.array(c) for c in zip(*PA24_BLADE_STATIONS))
    chord_at, thick_at, twist_at = (PchipInterpolator(share, c) for c in (chord, thick, twist))
    first = (P["clamp_r1"].value + 1.0) / PROP_RADIUS
    stations = np.r_[np.linspace(first, 0.30, 8)[:-1], np.linspace(0.30, 0.94, 9)[:-1], 0.94, 0.965, 0.985, 1.0]
    a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    along = 0.5 * (1 - np.cos(a))  # leading edge to trailing edge and back
    # Thickness along the chord: full near a third of it, rounded at both edges.
    body = np.sqrt(np.clip(along * (1 - along), 0, None)) * (1.62 - 1.02 * along)
    body /= body.max()
    ba = math.radians(blade_angle_deg)
    rows = []
    for r in stations:
        c, t = float(chord_at(r)), float(thick_at(r))
        front, edge = np.sin(a) >= 0, np.maximum(body, 0)
        wing_u, wing_v = (along - 0.36) * c, np.where(front, 0.8, -0.2) * t * edge
        round_u, round_v = -0.5 * c * np.cos(a), 0.5 * t * np.sin(a)
        k = float(np.clip((r - 0.17) / (0.31 - 0.17), 0, 1))
        k = k * k * (3 - 2 * k)
        u, v = round_u + (wing_u - round_u) * k, round_v + (wing_v - round_v) * k
        tw = math.radians(float(twist_at(r)) + P["blade_pitch_offset_deg"].value)
        dx, dt = -u * math.sin(tw) + v * math.cos(tw), -u * math.cos(tw) - v * math.sin(tw)
        rad = r * PROP_RADIUS
        rows.append(np.c_[X_HUB_BLADE_AXIS + dx, rad * math.cos(ba) - dt * math.sin(ba), rad * math.sin(ba) + dt * math.cos(ba)])
    return np.array(rows)


def _build_blade(index: int, blade_angle_deg: float) -> bd.Solid:
    """One separate Hartzell V8433N-7 blade: a butt in the clamp, then one smooth surface out to a 38.5 in radius."""
    side = skin(_blade_rows(blade_angle_deg))
    ends = [bd.Face(bd.Wire([e])) for e in side.edges() if e.is_closed]
    wing = bd.Solid(bd.Shell([side, *ends]))
    # Inside the clamp the blade ends in a thicker butt with a sloping shoulder
    r_in, r_out = P["blade_butt_r"].value, P["clamp_r1"].value
    butt, shank = 0.5 * P["blade_butt_dia"].value, 0.5 * P["blade_shank_dia"].value
    root = bd.Face(bd.Wire(bd.Polyline(*[(q[0], 0.0, q[1]) for q in (
        (0, r_in), (butt, r_in), (butt, r_out - 6.4), (shank, r_out - 0.3), (shank, r_out + 1.0), (0.7 * shank, r_out + 1.0), (0.7 * shank, r_out + 6.0), (0, r_out + 6.0),
    )], close=True).edges()))
    root = bd.Solid.revolve(root, 360.0, bd.Axis.Z).moved(_at_blade(blade_angle_deg))
    blade = single_solid(wing.fuse(root), f"V8433N-7 blade {index}")
    return with_role(
        styled(blade, f"V8433N_7_Propeller_Blade_{index}", BLADE_ALUMINUM),
        "propeller",
    )


def _build_prop_bolts() -> list[bd.Solid]:
    """6x 1/2-20 hex mounting bolts clamping HC-A2VK-1 onto the O-540-A1D5 crankshaft bushings."""
    out: list[bd.Solid] = []
    b_d = P["bolt_dia"].value - 0.25
    b_af = P["bolt_head_af"].value
    b_h = P["bolt_head_h"].value
    x_head_aft = X_HUB_AFT + P["hub_flange_t"].value + P["hub_seat_extra"].value + 0.15
    for idx, (bushing, (y, z)) in enumerate(zip(A1D5_I.PROP_FLANGE_BUSHINGS, _bolt_positions_yz(), strict=True), 1):
        tip = float(A1D5_I.X_PROP_FLANGE_BACK) + float(bushing.dim_b_len)
        x_shank_aft = max(tip + BUSHING_END_GAP + 0.15, X_SHIM_AFT + 0.20)
        shank = C.cyl_x(x_shank_aft, x_head_aft + 0.5, b_d, y, z)
        hex_face = bd.Plane((x_head_aft, y, z), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0)) * bd.RegularPolygon(  # xyz-ok: hex head on bolt axis
            b_af / math.sqrt(3.0), 6
        )
        head = bd.extrude(hex_face, b_h).solid()
        bolt = single_solid(shank.fuse(head), f"AN8 prop bolt {idx}")
        out.append(with_role(styled(bolt, f"AN8_Propeller_Mounting_Bolt_{idx}", Palette.MACHINED_STEEL), "propeller_bolts"))
    return out


def _screw_angles() -> list[float]:
    """Clock angles (degrees) of the ten screws round the spinner's edge."""
    steps = [P[f"spinner_screw_deg_{i}"].value for i in range(1, 4)]
    offsets = sorted({round(o, 3) for d in steps for o in (d, -d, 180.0 - d, d - 180.0)})
    return [P["blade_clock_deg"].value + o for o in offsets]


def _radial(x: float, angle_deg: float, r0: float, r1: float, dia: float) -> bd.Solid:
    c, s = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    return C.cyl_along((x, r0 * c, r0 * s), (x, r1 * c, r1 * s), dia)


def _build_spinner_adapter() -> bd.Solid:
    """Piper 16444-00: a flat on LW-16064's rim, a cone out past the starter's nose to the spinner, and the strip that the spinner is screwed to."""
    t, r_in, r_cone = P["adapter_t"].value, 0.5 * P["adapter_id"].value, P["adapter_cone_r"].value
    x0, x1 = X_SUPPORT_RIM + 0.2, X_DOME_BASE + 0.4
    x2 = X_DOME_BASE + P["adapter_strip"].value
    r_strip = spinner_radius_at(x2) - SKIN_T - 0.2
    x_bend, r_bend = X_DOME_BASE - P["adapter_bend_back"].value, P["adapter_bend_r"].value
    part = C.revolve_x([
        (x0, r_in), (x0, r_cone), (x_bend, r_bend), (x1, r_strip), (x2, r_strip),
        (x2, r_strip - t), (x1 + 1.1, r_strip - t), (x_bend + 1.1, r_bend - t), (x0 + t, r_cone - 1.6), (x0 + t, r_in),
    ])
    r_bc = 0.5 * P["adapter_bolt_circle"].value
    for i in range(12):  # SM para 7A-17b. The support LW-16064 has no holes yet, so the twelve bolts are not drawn
        ang = math.radians(i * 30.0)
        part = part.cut(C.cyl_x(x0 - 1.0, x0 + t + 1.0, 5.2, r_bc * math.cos(ang), r_bc * math.sin(ang)))
    for a in _screw_angles():
        part = part.cut(_radial(X_DOME_BASE + P["spinner_screw_back"].value, a, r_strip - 20.0, r_strip + 10.0, P["spinner_screw_dia"].value + 0.4))
    return with_role(
        styled(single_solid(part, "16444-00 adapter"), "16444_00_Spinner_Adapter", ADAPTER_ALUM),
        "spinner_bulkhead_aft",
    )


def _build_spinner_screws() -> list[bd.Solid]:
    """Ten screws round the spinner's edge, each into an anchor nut under the strip."""
    x, d = X_DOME_BASE + P["spinner_screw_back"].value, P["spinner_screw_dia"].value
    r_skin = spinner_radius_at(x)
    r_under = spinner_radius_at(X_DOME_BASE + P["adapter_strip"].value) - SKIN_T - 0.2 - P["adapter_t"].value
    out = []
    for i, a in enumerate(_screw_angles(), 1):
        head = bd.Solid.make_cone(0.5 * P["spinner_screw_head"].value, 0.3 * P["spinner_screw_head"].value, 2.4).moved(bd.Location((0, 0, r_skin + 0.2)))
        screw = C.cyl_along((0, 0, r_under - 7.0), (0, 0, r_skin + 1.0), d).fuse(head)
        nut = C.cyl_along((0, 0, r_under - 5.5), (0, 0, r_under - 0.4), 9.0).cut(C.cyl_along((0, 0, r_under - 9.0), (0, 0, r_under), d + 0.1))
        at = bd.Plane((x, 0, 0), x_dir=AHEAD, z_dir=(0, math.cos(math.radians(a)), math.sin(math.radians(a)))).location
        for part, name in ((screw, "Spinner_Screw"), (nut, "Spinner_Anchor_Nut")):
            out.append(with_role(styled(single_solid(part.moved(at), name), f"{name}_{i}", Palette.PLATED_BOLT_STEEL), "spinner"))
    return out


def _cutout_tool() -> bd.Solid:
    """What is cut from the spinner round one blade, in the blade's frame: a round hole that narrows to a neck between two tabs."""
    r, neck = P["spinner_cutout_r"].value, P["spinner_neck_half"].value
    aft = X_DOME_BASE + P["spinner_tab"].value - X_HUB_BLADE_AXIS
    hole = (bd.Circle(r) & bd.Pos(aft + 200.0, 0) * bd.Rectangle(400.0, 400.0)) + bd.Pos(aft - 60.0, 0) * bd.Rectangle(121.0, 2.0 * neck)
    y_round = math.sqrt(r * r - aft * aft)
    corners = [v for v in hole.vertices() if abs(v.X - aft) < 1.5 and min(abs(abs(v.Y) - y_round), abs(abs(v.Y) - neck)) < 1.5]
    hole = bd.fillet(corners, min(P["spinner_corner_r"].value, 0.49 * (y_round - neck)))
    return bd.extrude(bd.Pos(Z=60.0) * hole, DOME_RADIUS).solid()


def _spinner_profile() -> list[tuple[float, float]]:
    """The dome's outside as (x, radius), from the front edge of the adapter's strip to the tip."""
    n, length = 28, P["spinner_length"].value
    x_band = X_DOME_BASE + P["adapter_strip"].value  # straight over the adapter's strip, which also keeps the screw holes exact
    line = [(x := X_DOME_BASE + (1.0 - (1.0 - i / n) ** 1.6) * length, max(spinner_radius_at(x), 0.6)) for i in range(n + 1)]
    return [(x_band, spinner_radius_at(x_band))] + [p for p in line if p[0] > x_band + 4.0]


def _spinner_shell(outside: float, inside: float) -> bd.Solid:
    """The closed dome between two distances from its outer profile (positive outwards), before any cut."""
    profile = _spinner_profile()

    def line_at(by: float) -> list[tuple[float, float]]:
        if by == 0.0:
            return profile
        out = [(profile[0][0], profile[0][1] + by)]
        for (x0, r0), (x, r), (x1, r1) in zip(profile, profile[1:], profile[2:]):
            run = math.hypot(x1 - x0, r1 - r0)
            q = (x - by * (r1 - r0) / run, r + by * (x1 - x0) / run)
            if q[1] > 0.6 and q[0] < X_DOME_TIP + by:
                out.append(q)
        return [*out, (X_DOME_TIP + by, 0.6)]

    def at(p: tuple[float, float]) -> bd.Vector:
        return bd.Vector(p[0], 0.0, p[1])

    outer, inner = line_at(outside), line_at(inside)
    rim = [(X_DOME_BASE, DOME_RADIUS + inside), (X_DOME_BASE, DOME_RADIUS + outside)]
    line_of, curve = bd.Edge.make_line, bd.Edge.make_spline
    face = bd.Face(bd.Wire([
        line_of(at(rim[1]), at(outer[0])), curve([at(p) for p in outer]), line_of(at(outer[-1]), at(inner[-1])),
        curve([at(p) for p in reversed(inner)]), line_of(at(inner[0]), at(rim[0])), line_of(at(rim[0]), at(rim[1])),
    ]))
    return bd.Solid.revolve(face, 360.0, bd.Axis.X).rotate(bd.Axis.X, 35.0)  # the seam lies between two screws


def _build_spinner_dome() -> list[bd.Solid]:
    """Piper 16443-00 rounded spinner dome (352 mm across, 353 mm long), cut out round the blades, screwed on at its edge, and painted."""
    dome = _spinner_shell(0.0, -SKIN_T)
    before = dome.volume
    for clock in _clocks():
        dome = dome.cut(_cutout_tool().moved(_at_blade(clock)))
    for a in _screw_angles():
        dome = dome.cut(_radial(X_DOME_BASE + P["spinner_screw_back"].value, a, DOME_RADIUS - 20.0, DOME_RADIUS + 10.0, P["spinner_screw_dia"].value + 0.4))

    if not 0.75 * before < dome.volume < 0.95 * before:
        raise ValueError(f"spinner: the cut-outs left {dome.volume:.0f} of {before:.0f} mm3")
    plain = with_role(
        styled(single_solid(dome, "16443-00 spinner"), "16443_00_Spinner_Dome", LIVERY.BODY_TEAL),
        "spinner",
    )
    return LIVERY.painted_spinner(plain, spinner_radius_at, X_DOME_BASE, X_DOME_TIP, P["blade_clock_deg"].value)


@memo
def pa24_propeller_components() -> list[bd.Solid]:
    """Build all PA-24-250 Hartzell HC-A2VK-1 / V8433N-7 propeller and 16443-00 / 16444-00 spinner solids."""
    clk = P["blade_clock_deg"].value
    parts: list[bd.Solid] = [
        _build_hub_shim(),
        _build_spinner_adapter(),
        _build_hub(),
        *_build_pitch_change(),
        *(part for i, c in enumerate(_clocks(), 1) for part in _build_clamp(i, c)),
        *LIVERY.painted_blade(_build_blade(1, clk), 1, PROP_RADIUS),
        *LIVERY.painted_blade(_build_blade(2, clk + 180.0), 2, PROP_RADIUS),
        *_build_prop_bolts(),
        *_build_spinner_dome(),
        *_build_spinner_screws(),
    ]
    return with_motion(parts, "crank")


@model
def pa24_propeller_and_spinner() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-24-250 Hartzell propeller and spinner assembly."""
    return bd.Compound(children=pa24_propeller_components(), label="PA24_250_Hartzell_Propeller_and_Spinner")


if __name__ == "__main__":
    from cad import show

    show(pa24_propeller_and_spinner())
