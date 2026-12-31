"""What passes through the PA-24-250 firewall: the openings, and the boxes, flanges and seals fixed over them.

Piper's drawing 23066 is not available, so the positions are measured from photographs of real firewalls
(`scripts/solve_pa24_firewall_openings.py`). Both sides are measured. A pair shares one
number only where the two sides agree within the spread of the measurement.
`research/03_firewall_openings.md` lists every opening with its source, and the ones no photograph settles.

Airframe-local millimetres: the forward face of the lower panel is at x = -step_aft_depth and the crown's is at x = 0.
"""

from __future__ import annotations

from dataclasses import dataclass

import build123d as bd

from core import castings as C
from core.materials import Palette
from core.primitives import hex_head
from families.lycoming_parallel_valve.o540 import plumbing as PB
from powerplants.geometry import single_solid
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_FIREWALL as FW

PANEL_X = -FW["step_aft_depth"].value
CROWN_X = 0.0
THROUGH = 20.0  # how far a cutter reaches past the sheet, both ways
GAP = 0.1  # between a part and the sheet it stands on

HOT_BOX_PAINT = "#7d93a3"  # blue-grey on N8266P
FRESH_BOX_PAINT = "#33363a"  # black on N8266P
PLATE_ALUMINIUM = "#b9bdbf"
FITTING_BLUE = "#3f62a8"

TWIN_PITCH = 9.0  # between the two cables of grommet 22104-05
# Which cable goes through which hole is provisional (finding F22): each takes the one nearest its lever.
CONTROLS = {1: "throttle and mixture cables", 2: "propeller governor cable", 3: "carburetor heat cable", 4: "tachometer cable"}

# The three hose fittings at the upper right. Three pressure hoses come off with the engine (service manual 753-516, 7A-28); which stands where is inferred from the way each runs in photo A2.
CROWN_HOSES = {1: "manifold pressure hose", 2: "fuel pressure hose", 3: "oil pressure hose"}

Part = tuple[bd.Solid, str, str]  # shape, label, colour


@dataclass(frozen=True)
class Outlet:
    """Where a hose, cable or rod leaves the firewall, and how thick it is there."""

    name: str
    x: float  # forward end of the part it leaves from
    y: float
    z: float
    dia: float
    carries: str


def _v(name: str) -> float:
    return FW[name].value


def prism_yz(outline: list[tuple[float, float]], x0: float, x1: float) -> bd.Solid:
    """`castings.prism_yz` for an outline drawn either way round, so that a mirrored one does not extrude backwards."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, [*outline[1:], outline[0]]))
    return single_solid(C.prism_yz(outline if area > 0 else outline[::-1], x0, x1), "firewall prism")


def _screws(x: float, points: list[tuple[float, float]], dia: float = 6.5) -> list[bd.Solid]:
    """Round screw heads, sunk a little into the part they hold so that they fuse with it."""
    return [C.cyl_x(x - 0.5, x + 1.8, dia, y, z) for y, z in points]


def _tapered_block(x: tuple[float, float], back: tuple[float, float], front: tuple[float, float], z: tuple[float, float], side: float) -> bd.Solid:
    """A block between two heights whose plan runs from the |y| span `back` on the firewall to the |y| span `front`."""
    plan = [(x[0], back[0]), (x[0], back[1]), (x[1], front[1]), (x[1], front[0])]
    base = bd.make_face(bd.Polyline(*[(px, side * py, z[0]) for px, py in plan], close=True).edges())
    return single_solid(bd.extrude(base, amount=z[1] - z[0], dir=bd.Axis.Z.direction), "tapered block")


def _air_box(kind: str, side: str, part_number: str, colour: str) -> tuple[Part, bd.Solid, Outlet]:
    """A tapered sheet-metal box on a plate, the hole behind it, and where its hose starts."""
    s = 1.0 if side == "lh" else -1.0
    get = lambda name: _v(f"{kind}_box_{name}")  # noqa: E731
    inner = get("inner_y") if kind == "hot" else get(f"{side}_inner_y")
    outer, low, high = get("outer_y"), get("bottom_z"), get("top_z")
    wall, spigot_od, fold = _v("air_box_wall_t"), _v("air_box_spigot_od"), _v("air_box_corner_r")
    edge = 9.0  # plate showing round the box, for its screws
    x0 = PANEL_X + GAP
    x1 = x0 + get("depth")
    x2 = x1 + _v("air_box_spigot_len")

    back, front, height = (inner + edge, outer - 3.0), (get("front_inner_y"), get("front_outer_y")), (low, high)
    body = _tapered_block((x0, x1), back, front, height, s)
    body = body.fillet(fold, [e for e in body.edges() if e.center().X > x0 + 1.0])
    thin = lambda span: (span[0] + wall, span[1] - wall)  # noqa: E731
    hollow = _tapered_block((x0 - 1.0, x1 - wall), thin(back), thin(front), thin(height), s)
    hollow = hollow.fillet(fold - wall, [e for e in hollow.edges() if e.center().X > x0])

    plate = _tapered_block((x0, x0 + 2.0), (inner, outer), (inner, outer), (low - edge, high + edge), s)
    plate = plate.fillet(5.0, plate.edges().filter_by(bd.Axis.X))
    screws = [(s * y, z) for y in (inner + 4.5, 0.5 * (inner + outer), outer - 8.0) for z in (low - 4.5, high + 4.5)]
    y, z = s * get("spigot_y"), get("spigot_z")
    box = plate.fuse(body, C.cyl_x(x1 - 1.0, x2, spigot_od, y, z), *_screws(x0 + 2.0, screws, 5.5))
    box = box.cut(hollow, C.cyl_x(x1 - wall - 1.0, x2 + 1.0, spigot_od - 2 * wall, y, z))

    hand = side.upper()
    name = "Hot_Air" if kind == "hot" else "Fresh_Air"
    opening = _tapered_block((PANEL_X - THROUGH, PANEL_X + THROUGH), thin(back), thin(back), thin(height), s)
    carries = "warm air from the muffler shroud to the cabin" if kind == "hot" else "outside air from the lower cowling inlet to the cabin"
    label = f"{part_number}_Cabin_{name}_Box_{hand}"
    return (single_solid(box, label), label, colour), opening, Outlet(f"{name}_{hand}", x2, y, z, spigot_od + 6.0, carries)


def _steering_flange(side: str) -> tuple[Part, bd.Solid, Outlet]:
    y, z = _v(f"steering_{side}_y"), _v("steering_z")
    od, bore = _v("steering_flange_od"), _v("steering_opening_dia")
    x0, x1 = PANEL_X + GAP, PANEL_X + GAP + 2.0
    r = 0.38 * od * 0.7071
    ring = C.cyl_x(x0, x1, od, y, z).fuse(*_screws(x1, [(y + a * r, z + b * r) for a in (-1, 1) for b in (-1, 1)]))
    ring = ring.cut(C.cyl_x(x0 - 1.0, x1 + 1.0, bore, y, z))
    label = f"Steering_Rod_Boot_Flange_{side.upper()}"
    outlet = Outlet(f"Steering_{side.upper()}", x1, y, z, 16.0, "nose-wheel steering rod, inside a rubber boot")
    return (single_solid(ring, label), label, PLATE_ALUMINIUM), C.cyl_x(PANEL_X - THROUGH, PANEL_X + THROUGH, bore, y, z), outlet


def cable_heights(name: str) -> tuple[float, ...]:
    """How far above the middle of opening `name` each cable through it runs."""
    return (-TWIN_PITCH / 2, TWIN_PITCH / 2) if name == "Engine_Control_1" else (0.0,)


def _control_seal(i: int) -> tuple[list[Part], bd.Solid, Outlet]:
    """Oval plate 22103-02 with a screw either side, and the rubber grommet in it that the cables pass (Fig. 29). Number 1 takes two cables,
    22104-05; the others one, 22104-07. Number 4, for the tachometer, is in the crown."""
    y, z, front = _v(f"control_hole_{i}_y"), _v(f"control_hole_{i}_z"), CROWN_X if i == 4 else PANEL_X
    pitch, width, bore, hole = _v("control_screw_pitch"), _v("control_plate_w"), _v("control_cable_dia"), _v("control_hole_dia")
    ear, neck = 4.6, 17.0
    with bd.BuildSketch(bd.Plane.YZ) as sk:
        bd.Circle(width / 2)
        with bd.Locations((-pitch / 2, 0), (pitch / 2, 0)):
            bd.Circle(ear)
        bd.make_hull()
    x0, x1 = front + GAP, front + GAP + 2.0
    plate = bd.extrude(sk.sketch, amount=x1 - x0).fuse(*_screws(x1 - x0, [(-pitch / 2, 0.0), (pitch / 2, 0.0)], 5.5))
    plate = plate.moved(bd.Location((x0, y, z))).cut(C.cyl_x(x0 - 1.0, x1 + 1.0, neck, y, z))
    rubber = C.cyl_x(x0 - 3.0, x1 + 1.0, neck - 0.1, y, z).fuse(C.cyl_x(x1 + 0.05, x1 + 3.0, neck + 4.0, y, z))
    rubber = rubber.cut(*(C.cyl_x(x0 - 5.0, x1 + 5.0, bore, y, z + dz) for dz in cable_heights(f"Engine_Control_{i}")))
    label, seal = f"22103_02_Control_Cable_Seal_Plate_{i}", f"{'22104_05' if i == 1 else '22104_07'}_Control_Cable_Grommet_{i}"
    outlet = Outlet(f"Engine_Control_{i}", x1 + 3.0, y, z, bore, CONTROLS[i])
    parts = [(single_solid(plate, label), label, PLATE_ALUMINIUM), (single_solid(rubber, seal), seal, Palette.RUBBER_HOSE)]
    return parts, C.cyl_x(front - THROUGH, front + THROUGH, hole, y, z), outlet


def _grommet(label: str, x: float, y: float, z: float, hole: float, od: float, bore: float, carries: str) -> tuple[Part, bd.Solid, Outlet]:
    """Rubber ring in a sheet hole: a wide lip in front and a neck through the hole."""
    t = _v("sheet_t")
    ring = C.cyl_x(x + GAP, x + 4.0, od, y, z)
    ring = ring.fillet(1.5, [e for e in ring.edges() if e.center().X > x + 3.0])
    ring = ring.fuse(C.cyl_x(x - t - 1.0, x + 1.0, hole - 0.4, y, z)).cut(C.cyl_x(x - t - 2.0, x + 5.0, bore, y, z))
    return (single_solid(ring, label), label, Palette.RUBBER_HOSE), C.cyl_x(x - THROUGH, x + THROUGH, hole, y, z), Outlet(label, x + 4.0, y, z, bore, carries)


def _crown_fitting(i: int) -> tuple[Part, bd.Solid, Outlet]:
    """Straight bulkhead fitting: a nut on the firewall and a flared end for a hose."""
    y, z = _v(f"crown_fitting_{i}_y"), _v(f"crown_fitting_{i}_z")
    nut = C.locate(hex_head(17.5, 7.0, chamfer_top=0.5), bd.Vector(CROWN_X + GAP, y, z), bd.Axis.X.direction)
    end = CROWN_X + 27.0
    body = nut.fuse(C.cyl_x(CROWN_X + 5.0, end, 11.0, y, z))
    body = body.cut(C.cyl_x(CROWN_X - 1.0, end + 1.0, 6.0, y, z))
    label = f"Firewall_Hose_Fitting_{i}"
    carries = CROWN_HOSES[i]
    return (single_solid(body, label), label, FITTING_BLUE), C.cyl_x(CROWN_X - THROUGH, CROWN_X + THROUGH, 11.5, y, z), Outlet(label, end, y, z, 14.0, carries)


def _defrost_plate() -> tuple[Part, bd.Solid, Outlet]:
    """22352-00: a square plate with a short tube for the defroster hose, in the crown."""
    y, z, w, od = _v("defrost_plate_y"), _v("defrost_plate_z"), _v("defrost_plate_w"), _v("defrost_tube_od")
    x0, end = CROWN_X + GAP, CROWN_X + 36.0
    plate = bd.extrude(bd.Plane((x0, y, z), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * bd.RectangleRounded(w, w, 6.0), amount=2.0).solids()[0]  # xyz-ok: directions
    corner = w / 2 - 8.0
    body = plate.fuse(C.cyl_x(x0, end, od, y, z), *_screws(x0 + 2.0, [(y + a * corner, z + b * corner) for a in (-1, 1) for b in (-1, 1)]))
    body = body.cut(C.cyl_x(x0 - 1.0, end + 1.0, od - 2.4, y, z))
    label = "22352_00_Defroster_Air_Plate"
    return (single_solid(body, label), label, PLATE_ALUMINIUM), C.cyl_x(CROWN_X - THROUGH, CROWN_X + THROUGH, od + 2.0, y, z), Outlet("Defroster_Air", end, y, z, od + 6.0, "warm air from the muffler shroud to the windscreen")


def firewall_openings() -> tuple[list[Part], list[bd.Solid], list[bd.Solid], list[Outlet]]:
    """Parts over the openings, cutters for the lower panel, cutters for the crown, and every outlet. Airframe-local."""
    lower, crown = [], []
    for side in ("lh", "rh"):
        lower.append(_air_box("hot", side, "22343_00", HOT_BOX_PAINT))
        lower.append(_air_box("cabin", side, "22492_00", FRESH_BOX_PAINT))
        lower.append(_steering_flange(side))
    lower.extend(_control_seal(i) for i in range(1, 4))
    crown.append(_control_seal(4))
    hole, bore = _v("cable_hole_dia"), _v("cable_grommet_bore")
    for i in (1, 2):
        lower.append(
            _grommet(f"Cable_Grommet_LH_{i}", PANEL_X, _v(f"cable_hole_{i}_y"), _v(f"cable_hole_{i}_z"), hole, hole + 8.0, bore, "electrical cables; which ones are not settled")
        )
    crown.extend(_crown_fitting(i) for i in CROWN_HOSES)
    hole = _v("crown_line_hole")
    crown.append(_grommet("Primer_Line_Grommet", CROWN_X, _v("crown_line_y"), _v("crown_line_z"), hole, hole + 8.0, PB.LINE_OD + 0.2, "the primer line, by inference; the thin fourth line of photo A2"))
    crown.append(_defrost_plate())

    parts = [q for p, _, _ in lower + crown for q in (p if isinstance(p, list) else [p])]
    outlets = [o for _, _, o in lower + crown]
    y, z, dia = _v("control_shaft_y"), _v("control_shaft_z"), _v("control_shaft_dia")
    for tag, s in (("LH", 1.0), ("RH", -1.0)):
        outlets.append(Outlet(f"Control_Shaft_{tag}", _v("crossbeam_depth"), s * y, z, dia - 3.0, "control-wheel shaft, which slides forward"))
    return parts, [c for _, c, _ in lower], [c for _, c, _ in crown], outlets


def well_edge_yz(inset: float = 0.0) -> list[tuple[float, float]]:
    """Left edge of the nose-wheel opening from top to bottom, `inset` further out."""
    flat = _v("well_angle_flat_w")
    return [
        (_v("well_angle_top_y") - flat + inset, _v("wheel_well_top_z") + inset),
        (_v("well_angle_mid_y") - flat + inset, _v("well_angle_mid_z")),
        (_v("well_angle_low_y") - flat + inset, _v("well_angle_low_z")),
        (_v("wheel_well_bottom_half_w") + inset, _v("bottom_z")),
    ]


def wheel_well_prism(x0: float, x1: float, inset: float = 0.0, bottom_z: float | None = None) -> bd.Solid:
    """The nose-wheel opening as a volume along X: narrow with round corners at the top, wide at the bottom."""
    edge = well_edge_yz(inset)
    foot = edge[-1]
    if bottom_z is not None and bottom_z < foot[1]:
        edge.append((foot[0], bottom_z))
    elif bottom_z is not None:
        above = edge[-2]
        share = (bottom_z - above[1]) / (foot[1] - above[1])
        edge[-1] = (above[0] + share * (foot[0] - above[0]), bottom_z)
    outline = [*edge, *((-y, z) for y, z in reversed(edge))]
    prism = prism_yz(outline, x0, x1)
    top = edge[0][1]
    corners = [e for e in prism.edges().filter_by(bd.Axis.X) if abs(e.center().Z - top) < 0.01]
    return single_solid(prism.fillet(_v("wheel_well_corner_r") + inset, corners), "wheel well prism")
