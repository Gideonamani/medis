"""Champion CH48000-series spin-on oil filter: exterior with the Champion label, and a quarter-section cutaway.

Local frame (accessories/README.md contract): the gasket seal face is the plane X = 0, the filter axis runs along +X
away from the engine, and the thread axis is the origin. The male 3/4-16 stud of the -2A filters reaches into -X,
into the adapter. `seal_port()` publishes the seal face as a `core.ports` port whose +Z points back along -X,
toward the part it mates with.

Solids are built Z-up (seal face at Z = 0) and turned into the contract frame once, at the end.
Dimensions and their evidence are in `spec.py`.
"""

from __future__ import annotations

import math

import build123d as bd

from accessories.champion_oil_filter.spec import SERIES, VARIANTS, mm
from core.part import Part
from core.ports import Envelope, Frame, Port

WHITE = "#f1f0ea"
STEEL = "#9ea4aa"
ZINC = "#c9ccd0"
RUBBER = "#1c1c1c"
MEDIA = "#b69a68"
LOGO_BLACK = "#121212"
LOGO_RED = "#c8102e"
LOGO_WHITE = "#fafafa"

# Label layer thicknesses, stacked outward from the can so no two solids overlap.
_PRINT = 0.15

_TO_CONTRACT = bd.Rot(Y=90)  # Z-up build frame -> filter axis along +X


def _cyl(diameter: float, z: float, length: float) -> bd.Solid:
    return bd.Pos(Z=z) * bd.Cylinder(diameter / 2, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def _ring(outer: float, inner: float, z: float, length: float) -> bd.Solid:
    return _cyl(outer, z, length) - _cyl(inner, z - 1, length + 2)


def _stations(part_number: str) -> dict[str, float]:
    """Axial stations (Z-up build frame) for one variant."""
    length = float(VARIANTS[part_number].length.value)
    plate_z = mm("gasket_height") - 1.2
    seam_top = plate_z + mm("seam_height")
    can_top = length - mm("hex_height") - mm("tab_plate_thickness")
    return {"length": length, "plate_z": plate_z, "seam_top": seam_top, "can_top": can_top}


def _label_shell(radius: float, layer: int, z: float, height: float) -> bd.Solid:
    """A thin band on the +Y half of the can, `layer` print thicknesses out from its surface."""
    r0 = radius + layer * _PRINT
    band = _ring(2 * (r0 + _PRINT), 2 * r0, z, height)
    return band & bd.Box(4 * radius, 2 * radius, height + 2, align=(bd.Align.CENTER, bd.Align.MIN, bd.Align.MIN)).moved(
        bd.Location((0, 0, z - 1)))


def _facing_plus_y(z: float) -> bd.Plane:
    """A plane through the can axis at height `z`, read from +Y with the filter standing on its base."""
    return bd.Plane(origin=(0, 0, z), x_dir=(-1, 0, 0), z_dir=(0, 1, 0))


def _projected(face_2d, plane: bd.Plane, radius: float, layer: int, z: float, height: float) -> bd.Solid:
    """Project a flat outline radially-ish (along Y) onto one print layer of the can."""
    prism = bd.extrude(plane * face_2d, amount=2 * radius, both=True)
    return prism & _label_shell(radius, layer, z, height)


def _champion_label(radius: float, centre_z: float, part_number: str) -> list[tuple[str, bd.Shape, str]]:
    """The Champion Aerospace mark: black oval, red box with white CHAMPION, AEROSPACE under it, and the print below."""
    plane = _facing_plus_y(centre_z)
    oval_w, oval_h = 58.0, 34.0
    oval = _projected(bd.Ellipse(oval_w / 2, oval_h / 2), plane, radius, 0, centre_z - oval_h, 2 * oval_h)
    box = _projected(bd.Pos(0, 3.2) * bd.Rectangle(40.0, 10.5), plane, radius, 1, centre_z - oval_h, 2 * oval_h)
    word = _projected(bd.Pos(0, 3.2) * bd.Text("CHAMPION", 7.2, font_style=bd.FontStyle.BOLD),
                      plane, radius, 2, centre_z - oval_h, 2 * oval_h)
    aero = _projected(bd.Pos(0, -7.0) * bd.Text("AEROSPACE", 4.2, font_style=bd.FontStyle.BOLD),
                      plane, radius, 1, centre_z - oval_h, 2 * oval_h)
    print_z = centre_z - oval_h / 2 - 5.0
    lines = bd.Pos(0, -5.0) * bd.Text("AVIATION SPIN-ON OIL FILTER", 3.6)
    lines += bd.Pos(0, -11.0) * bd.Text(part_number, 5.0, font_style=bd.FontStyle.BOLD)
    lines += bd.Pos(0, -16.5) * bd.Text("MADE IN U.S.A.   FAA-PMA", 3.0)
    text = _projected(lines, _facing_plus_y(print_z), radius, 0, print_z - 22, 26)
    # The print is black ink on the can like the oval, so both are one part. Kept apart, the print floats in the
    # full-assembly audit: it samples the can's tall side triangles about every 24 mm, and the lines fall between.
    black_ink = bd.Compound(list(oval.solids()) + list(text.solids()))
    return [
        ("spin_on_canister_label_black_ink", black_ink, LOGO_BLACK),
        ("spin_on_canister_label_red_box", box, LOGO_RED),
        ("spin_on_canister_label_champion", word, LOGO_WHITE),
        ("spin_on_canister_label_aerospace", aero, LOGO_WHITE),
    ]


def _tab_plate(z: float) -> bd.Solid:
    t = mm("tab_plate_thickness")
    reach = mm("tab_reach")
    outline = bd.Circle(mm("tab_plate_d") / 2)
    for sign in (1, -1):
        outline += bd.Pos(sign * reach / 2, 0) * bd.SlotCenterToCenter(reach, 9.0)
    plate = bd.extrude(outline, amount=t)
    for sign in (1, -1):
        plate -= bd.Pos(sign * (reach - 0.5), 0, -1) * bd.Cylinder(
            mm("tab_hole_d") / 2, t + 2, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return bd.Pos(Z=z) * plate


def _hex_nut(z: float, height: float) -> bd.Solid:
    circumradius = mm("hex_across_flats") / math.sqrt(3)
    nut = bd.extrude(bd.RegularPolygon(circumradius, 6), amount=height)
    nut = bd.chamfer(nut.edges().filter_by_position(bd.Axis.Z, height - 0.01, height + 0.01), 0.8)
    nut -= bd.Pos(Z=height - 1.0) * bd.Cylinder(5.0, 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return bd.Pos(Z=z) * nut


def _spring(bottom, ceiling):
    wire = mm("spring_wire")
    turns = int(SERIES["spring_turns"].value)
    height = ceiling - bottom - wire
    path = bd.Helix(height / turns, height, mm("spring_radius"))
    section = bd.Plane(origin=path @ 0, z_dir=path % 0) * bd.Circle(wire / 2)
    coil = bd.sweep(section, path=path, is_frenet=True)
    return bd.Pos(Z=bottom + (ceiling - bottom - coil.bounding_box().size.Z) / 2
                  - coil.bounding_box().min.Z) * coil


def _diaphragm(base, closed):
    # Fixed inner lip. The outer edge flexes up under inlet pressure.
    inner, outer = mm("neck_od") / 2, mm("diaphragm_od") / 2
    rim = base if closed else base + mm("diaphragm_lift")
    skin = mm("diaphragm_skin")
    section = bd.Plane.XZ * bd.Polygon((inner, base), (outer, rim),
                                        (outer, rim + skin), (inner, base + skin), align=None)
    return bd.revolve(section, axis=bd.Axis.Z)


def _element(base: float, seat: float, top: float, variant, state):
    """Both ends seal the folded sheet and tube."""
    od, bore, cap = mm("element_od"), mm("outlet_bore"), mm("cap_thickness")
    lower = _ring(od, bore, seat, cap).fuse(_ring(mm("neck_od"), bore, base, seat - base))
    upper = _cyl(od, top, cap)
    start = seat + cap
    span = top - start
    folds = int(SERIES["pleats"].value)

    def profile(inset):
        points = []
        for i in range(2 * folds):
            angle = math.pi * i / folds
            radius = (od / 2 if i % 2 else mm("fold_root_radius") + mm("fold_skin")) - inset
            points.append((radius * math.cos(angle), radius * math.sin(angle)))
        return bd.Polygon(*points, align=None)

    sheet = profile(0) - profile(mm("fold_skin"))
    media = bd.Pos(Z=start) * bd.extrude(sheet, amount=span)
    tube = _ring(mm("tube_od"), mm("tube_id"), start, span)
    rows, columns = (int(SERIES[key].value) for key in ("tube_rows", "tube_columns"))
    # Each transverse cutter makes two opposite holes. Keep them off the section planes.
    tool = bd.Rot(Y=90) * _cyl(mm("tube_hole_d"), -od / 2, od)
    holes = [bd.Pos(Z=start + span * (row + .5) / rows) * bd.Rot(Z=360 * (col + .5) / columns) * tool
             for row in range(rows) for col in range(columns // 2)]
    # Circumferential ribs between rows simplify the corrugated steel support.
    ribs = [_ring(mm("tube_od") + 2 * mm("rib_height"), mm("tube_id"),
                  start + span * i / rows - mm("rib_width") / 2, mm("rib_width"))
            for i in range(1, rows)]
    tube = tube.fuse(*ribs).cut(*holes)
    hardware = [("filter_inlet_end_cap", lower, ZINC),
                ("filter_anti_drainback", _diaphragm(base, state == "shutdown"), RUBBER),
                ("filter_dome_spring", _spring(top + cap, top + mm("dome_space") - mm("can_wall")), STEEL)]
    if variant.internal_bypass:
        upper -= _cyl(mm("bypass_port"), top - cap, 3 * cap)
        lift = mm("bypass_lift") if state == "bypass" else 0
        thick = mm("poppet_thickness")
        poppet = _cyl(mm("poppet_d"), top - thick - lift, thick)
        hardware.append(("filter_bypass_poppet", poppet, ZINC))
    hardware.append(("filter_closed_end_cap", upper, ZINC))
    return media, tube, hardware


def _filter_z_up(part_number: str, cutaway: bool, state: str = "normal") -> list[tuple[str, bd.Shape, str]]:
    v = VARIANTS[part_number]
    if state not in ("normal", "shutdown") and not (state == "bypass" and v.internal_bypass):
        raise ValueError(f"Unsupported filter state {state} for {part_number}")
    st = _stations(part_number)
    diameter = mm("diameter")
    radius = diameter / 2
    wall = mm("can_wall")
    thread = v.thread_major
    plate_z, seam_top, can_top = st["plate_z"], st["seam_top"], st["can_top"]
    plate_t = mm("base_plate_thickness")

    gasket = _ring(mm("gasket_od"), mm("gasket_id"), 0.0, mm("gasket_height"))

    plate_inner = thread if v.thread_class == "2A" else thread - 1.7  # 2B: the hub carries the female thread
    plate = _ring(diameter - 2 * mm("seam_radial"), plate_inner, plate_z, plate_t)
    plate -= _ring(mm("gasket_od"), mm("gasket_id"), plate_z - 0.1, mm("gasket_height") - plate_z + 0.1)
    count = int(SERIES["inlet_hole_count"].value)
    for i in range(count):
        a = 2 * math.pi * (i + 0.5) / count
        r = mm("inlet_hole_pcd") / 2
        plate -= bd.Pos(r * math.cos(a), r * math.sin(a)) * _cyl(mm("inlet_hole_d"), plate_z - 1, plate_t + 2)

    hub = _ring(mm("hub_od"), plate_inner, 0.6, plate_z - 0.6)

    seam = _ring(diameter, diameter - 2 * mm("seam_radial"), plate_z, mm("seam_height"))
    seam = bd.fillet(seam.edges().filter_by(bd.GeomType.CIRCLE).filter_by(
        lambda e: e.radius > radius - 0.01), 1.6)

    shoulder = mm("shoulder_radius")
    outer = _cyl(diameter, seam_top, can_top - seam_top)
    outer = bd.fillet(outer.edges().filter_by_position(bd.Axis.Z, can_top - 0.01, can_top + 0.01), shoulder)
    inner = _cyl(diameter - 2 * wall, seam_top - 1, can_top - wall - seam_top + 1)
    inner = bd.fillet(inner.edges().filter_by_position(bd.Axis.Z, can_top - wall - 0.01, can_top - wall + 0.01),
                      shoulder - wall)
    can = outer - inner

    media_top = can_top - mm("dome_space")
    media, tube, caps = _element(plate_z + plate_t, seam_top, media_top, v, state)

    tab_plate = _tab_plate(can_top)
    nut = _hex_nut(can_top + mm("tab_plate_thickness"), mm("hex_height"))

    straight = can_top - shoulder - seam_top
    label_centre = seam_top + 0.62 * straight
    parts: list[tuple[str, bd.Shape, str]] = [
        ("filter_base_seal", gasket, RUBBER),
        ("canister_base", plate, STEEL),
        ("canister_base_hub", hub, STEEL),
        ("spin_on_canister", can, WHITE),
        ("spin_on_canister_base_seam", seam, WHITE),
        ("spin_on_canister_tab_plate", tab_plate, ZINC),
        ("canister_wrench_nut", nut, ZINC),
        ("filter_media_study", media, MEDIA),
        ("perforated_center_tube_envelope", tube, STEEL),
        *caps,
        *_champion_label(radius, label_centre, v.part_number),
    ]
    if v.thread_class == "2A":
        stud = _cyl(thread, -mm("stud_length"), mm("stud_length") + plate_z + plate_t)
        stud = bd.chamfer(stud.edges().filter_by_position(bd.Axis.Z, -mm("stud_length") - 0.01,
                                                          -mm("stud_length") + 0.01), 1.0)
        stud -= _cyl(mm("outlet_bore"), -mm("stud_length") - 1, mm("stud_length") + plate_z + plate_t + 2)
        parts.insert(3, ("canister_base_threaded_stud", stud, ZINC))

    if cutaway:
        # Quarter section on the side away from the label.
        wedge = bd.Pos(Z=-30) * bd.Box(radius + 5, radius + 5, st["length"] + 60,
                                       align=(bd.Align.MIN, bd.Align.MAX, bd.Align.MIN))
        cut = []
        for name, shape, color in parts:
            if name.startswith("spin_on_canister_label"):
                cut.append((name, shape, color))
                continue
            kept = shape - wedge
            if kept.solids():
                cut.append((name, kept, color))
        parts = cut
    return parts


def _single(shape: bd.Shape) -> bd.Shape:
    """One solid, or for lettering a flat compound of solids (no children, so assemblies keep it as one leaf)."""
    solids = shape.solids()
    return solids[0] if len(solids) == 1 else bd.Compound(list(solids))


def build_filter_parts(part_number: str = "CH48111-1", cutaway: bool = False, *, state: str = "normal") -> list[tuple[str, bd.Shape, str]]:
    """(label, shape, colour) for every solid, in the contract frame (seal face X = 0, axis +X)."""
    if part_number not in VARIANTS:
        raise ValueError(f"Unknown Champion filter {part_number!r}; known: {', '.join(VARIANTS)}")
    return [(name, _single(_TO_CONTRACT * shape), color) for name, shape, color in _filter_z_up(part_number, cutaway, state)]


def build_filter(part_number: str = "CH48111-1", cutaway: bool = False, *, state: str = "normal") -> bd.Compound:
    children = []
    for name, shape, color in build_filter_parts(part_number, cutaway, state=state):
        shape.label = name
        shape.color = bd.Color(color)
        children.append(shape)
    view = "cutaway" if cutaway else "exterior"
    return bd.Compound(label=f"Champion {part_number} spin-on oil filter {view}", children=children)


def seal_port(part_number: str = "CH48111-1") -> Port:
    """The gasket seal face: origin on the thread axis at X = 0, +Z pointing back toward the adapter (-X)."""
    v = VARIANTS[part_number]
    return Port(
        "seal",
        Frame(origin=(0.0, 0.0, 0.0), z_axis=(-1.0, 0.0, 0.0), x_axis=(0.0, 1.0, 0.0)),
        kind="fluid",
        size=mm("gasket_od"),
        standard=f"{v.thread}-{v.thread_class}",
        source=str(SERIES["gasket_od"].source),
    )


def build_part(part_number: str = "CH48111-1", cutaway: bool = False) -> Part:
    """The filter as a `core.part.Part`: its solids, the seal port, and the space it occupies.

    Place it on an adapter with `core.ports.mate(adapter_seal_port, part.port("seal"))`.
    """
    length = float(VARIANTS[part_number].length.value)
    radius = mm("diameter") / 2 + 3 * _PRINT  # include all three printed layers
    stud = mm("stud_length") if VARIANTS[part_number].thread_class == "2A" else 0.0
    can = Envelope("can", Frame(), (-stud, -radius, -radius), (length, radius, radius), "keep_out")
    return Part.build(
        f"champion_{part_number.lower().replace('-', '_')}",
        ports=[seal_port(part_number)],
        envelopes=[can],
        solids=[shape for _, shape, _ in build_filter_parts(part_number, cutaway)],
        part_number=part_number,
        metadata={"manufacturer": "Champion Aerospace", "series": "CH48000",
                  "thread": f"{VARIANTS[part_number].thread}-{VARIANTS[part_number].thread_class}"},
    )
