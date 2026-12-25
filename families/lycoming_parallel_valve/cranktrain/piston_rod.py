"""Lycoming IO-320-B1A Connecting Rod (78030-S) & High-Comp Piston (14D23912).

Local unit orientation (before placement into cylinder station):
  - Big-end bearing bore centered at (0, 0, 0) with bore axis along X.
  - Rod shank extends along +Y (distance = conrod_length = 165.10 mm to wrist pin).
  - Piston crown faces +Y.

When placed into a cylinder station via `place_piston_rod(...)`, the big-end tracks
the exact crankpin (Y, Z) and the piston reciprocates strictly along the cylinder Y axis.
"""

from __future__ import annotations

import math
import build123d as bd
from cad import model
from cad.build123d import memo

from core.materials import Palette
from core.part_motion import with_motion
from core.part_roles import with_role
from core.primitives import hex_head, label_shape
from core.shared_parts import shared
from families.lycoming_parallel_valve import reference_interfaces as I
from families.lycoming_parallel_valve.baseline_spec import B as S
from families.lycoming_parallel_valve.reference_spec import R as S_B1A

SYSTEM_TAG = "cranktrain"


# (length, big_end_bore, crankpin_dia, crankpin_width, big_end_width, small_end_width, bolt_dia, pin_dia)
RodValues = tuple[float, float, float, float, float, float, float, float]
_ROD_FIELDS = ("conrod_length", "conrod_big_end_bore", "crankpin_dia", "crankpin_width", "conrod_big_end_width",
               "conrod_small_end_width", "conrod_bolt_dia", "piston_pin_dia")
B1A_ROD_PART_NUMBER = "78030"


def rod_values(spec=S) -> RodValues:
    """Connecting-rod values of a variant: each from its spec, else the family baseline's (the 78030-S rod)."""
    return tuple(float(getattr(spec, n, getattr(S, n))) for n in _ROD_FIELDS)  # type: ignore[return-value]


def rod_part_number(interfaces=I) -> str:
    """The rod a variant fits: its interfaces' `CONROD_PART_NUMBER`, else the B1A's 78030."""
    return str(getattr(interfaces, "CONROD_PART_NUMBER", B1A_ROD_PART_NUMBER))


_B1A_ROD: RodValues = rod_values(S)


def _along_shank(y: float, longer: float, growth: float) -> float:
    """Where a point `y` of the 78030's shank outline goes on a rod whose centres are `longer` apart and whose big-end
    bore radius is `growth` larger: each end keeps its shape, and the plain shank between 50 and 136 mm stretches."""
    share = min(max((y - 50.0) / 86.0, 0.0), 1.0)
    return y + growth * (1.0 - share) + longer * share


def _shank_profile_sketch(plane: bd.Plane, L: float, inset: float = 0.0, growth: float = 0.0) -> bd.Sketch:
    """Create a smooth, generously filleted forged H-beam outer silhouette in YZ.

    On `bd.Plane.YZ`, local X = world +Y (along rod axis), local Y = world +Z.
    Smooth tangent splines blend the tapered shank organically into both the big-end
    ring and the small-end eye without sharp corners.
    """
    upper_pts = [
        (20.0, 29.4 - inset),
        (28.0, 24.7 - inset),
        (37.0, 18.4 - inset),
        (50.0, 14.9 - inset),
        (86.0, 12.6 - inset),
        (124.0, 10.6 - inset),
        (136.0, 11.4 - inset),
        (145.5, 14.7 - inset),
        (152.5, 19.3 - inset),
        (L - 6.5, 19.3 - inset),
    ]
    longer = L - _B1A_ROD[0]
    upper_pts = [*((_along_shank(y, longer, growth), z) for y, z in upper_pts[:-1]), upper_pts[-1]]
    lower_pts = [(y, -z) for y, z in reversed(upper_pts)]

    with bd.BuildSketch(plane) as sk:
        with bd.BuildLine():
            bd.Spline(upper_pts)
            bd.Line(upper_pts[-1], lower_pts[0])
            bd.Spline(lower_pts)
            bd.Line(lower_pts[-1], upper_pts[0])
        bd.make_face()
    return sk.sketch


def _hbeam_pocket_sketch(
    plane: bd.Plane,
    L: float,
    inset: float = 0.0,
    growth: float = 0.0,
) -> bd.Sketch:
    """Create a tapered forged H-beam lightening pocket profile in YZ."""
    y0 = 46.0 + growth + inset
    y1 = L - 29.0 - inset
    z0 = 10.2 - inset
    z1 = 5.8 - inset
    r_end = max(3.0, z1 - 0.4)

    with bd.BuildSketch(plane) as sk:
        pts = [
            (y0, +z0),
            (y1, +z1),
            (y1, -z1),
            (y0, -z0),
        ]
        bd.Polygon(*pts)
        bd.fillet(bd.vertices(), radius=r_end)
    return sk.sketch


def _chamfered_ring_x(
    center_yz: tuple[float, float],
    radius: float,
    width: float,
    chamfer: float = 0.9,
) -> bd.Part:
    """Build an X-aligned circular boss with crisp machined bevels on ±X outer rims."""
    hw = width / 2.0
    c = min(chamfer, hw * 0.4)
    cy, cz = center_yz
    sections = [
        (-hw, radius - c),
        (-hw + c, radius),
        (+hw - c, radius),
        (+hw, radius - c),
    ]
    with bd.BuildPart() as bp:
        for x_pos, r_sec in sections:
            with bd.BuildSketch(bd.Plane.YZ.offset(x_pos)):
                with bd.Locations((cy, cz)):
                    bd.Circle(radius=r_sec)
        bd.loft(ruled=True)
    return bp.part


@memo
def build_conrod_unit(rod: RodValues = _B1A_ROD, part_number: str = B1A_ROD_PART_NUMBER) -> bd.Compound:
    """Build one forged H-beam connecting rod with cap, shells, bushing & bolts: the Lycoming 78030-S, or another of its
    shape at its own sizes (`rod_values`). The comments give the 78030-S's."""
    L, big_end_bore, crankpin_dia, crankpin_width, big_end_width, small_end_width, bolt_dia, pin_dia = rod
    r_big_bore = big_end_bore / 2.0            # 29.048 mm
    growth = r_big_bore - _B1A_ROD[1] / 2.0    # 0: the big end keeps its wall and bolt clearance around another bore
    r_pin_crank = crankpin_dia / 2.0           # 26.9875 mm
    r_big_od = r_big_bore + 8.3                # 37.35 mm
    # Keep machined cheek width just inside crankpin web clearance (±17.5 mm)
    w_big = big_end_width - 0.6       # 34.8 mm

    r_small_id = pin_dia / 2.0        # 14.28 mm
    r_small_bush_od = r_small_id + 2.4         # 16.68 mm
    r_small_od = r_small_bush_od + 6.5         # 23.18 mm
    w_small = small_end_width         # 32.0 mm

    # 3.0 in rod-bolt centres (±38.1 mm), the usual proportion for the 2.287 in big-end bore; the old
    # 3.19 in spacing put the cap bolts / nuts 102 mm from the crank axis at BDC-down, through the
    # closed forward belly of the crankcase (research/05)
    bolt_z = 1.5 * 25.4 + growth               # 38.1 mm bolt center from axis
    r_bolt = bolt_dia / 2.0           # 4.7625 mm
    pad_y = 16.5                               # Machined bolt-head / nut spot-face Y distance
    split_half = 0.15                          # 0.30 mm crisp parting groove at Y=0

    # --- 1. Master Forged Connecting Rod + Cap Body (split cleanly at Y=0 afterward) ---
    with bd.BuildPart() as master_bp:
        # 1a. Machined big-end housing ring with chamfered ±X thrust faces
        bd.add(_chamfered_ring_x((0.0, 0.0), r_big_od, w_big, chamfer=1.0))

        # 1b. Stepped forged stiffening arch rib around the cap back (-Y side, Fig 7 item 1)
        with bd.BuildPart() as cap_rib_bp:
            for x_pos, r_rib in [
                (-9.2, r_big_od + 0.8),
                (-7.8, r_big_od + 2.1),
                (+7.8, r_big_od + 2.1),
                (+9.2, r_big_od + 0.8),
            ]:
                with bd.BuildSketch(bd.Plane.YZ.offset(x_pos)):
                    bd.Circle(radius=r_rib)
            bd.loft(ruled=True)
            # Restrict stiffening arch strictly to cap side (Y <= -3.0)
            with bd.BuildSketch(bd.Plane.YZ.offset(-12.0)):
                with bd.Locations((24.0, 0.0)):
                    bd.Rectangle(54.0, 90.0)
            bd.extrude(amount=24.0, mode=bd.Mode.SUBTRACT)
        bd.add(cap_rib_bp.part)

        # 1c. Sculpted bolt bosses + distinct alignment shoulder ears at Y=0 (both ±Z)
        for sz in (+1, -1):
            # Main forged bolt boss cheek (drafted along X, smoothly rounded)
            with bd.BuildPart() as boss_bp:
                for x_pos, dy, dz, rad in [
                    (-12.0, 32.8, 15.2, 4.2),
                    (-10.8, 34.4, 16.6, 4.8),
                    (+10.8, 34.4, 16.6, 4.8),
                    (+12.0, 32.8, 15.2, 4.2),
                ]:
                    with bd.BuildSketch(bd.Plane.YZ.offset(x_pos)):
                        with bd.Locations((0.0, sz * (bolt_z - 0.6))):
                            bd.RectangleRounded(dy, dz, radius=rad)
                bd.loft(ruled=True)
            bd.add(boss_bp.part)

            # Distinct stepped alignment shoulder ears flanking the Y=0 parting plane
            with bd.BuildPart() as ear_bp:
                for x_pos, dy, dz, rad in [
                    (-13.8, 7.6, 17.6, 2.0),
                    (-12.6, 9.2, 19.0, 2.4),
                    (+12.6, 9.2, 19.0, 2.4),
                    (+13.8, 7.6, 17.6, 2.0),
                ]:
                    with bd.BuildSketch(bd.Plane.YZ.offset(x_pos)):
                        with bd.Locations((0.0, sz * (bolt_z - 0.3))):
                            bd.RectangleRounded(dy, dz, radius=rad)
                bd.loft(ruled=True)
            bd.add(ear_bp.part)

        # 1d. Small-end eye with chamfered ±X faces
        bd.add(_chamfered_ring_x((L, 0.0), r_small_od, w_small, chamfer=0.8))

        # 1e. Smoothly blended forged H-beam shank with chamfered rib crests
        shank_secs = [
            _shank_profile_sketch(bd.Plane.YZ.offset(x_pos), L, inset=inset, growth=growth)
            for x_pos, inset in [
                (-12.2, 1.15),
                (-10.8, 0.0),
                (+10.8, 0.0),
                (+12.2, 1.15),
            ]
        ]
        bd.add(bd.loft(shank_secs, ruled=True))

        # 1f. Drafted forged H-beam lightening pockets on +X and -X faces
        pkt_pos_secs = [
            _hbeam_pocket_sketch(bd.Plane.YZ.offset(2.8), L, inset=1.5, growth=growth),
            _hbeam_pocket_sketch(bd.Plane.YZ.offset(12.8), L, inset=0.0, growth=growth),
        ]
        bd.add(bd.loft(pkt_pos_secs, ruled=True), mode=bd.Mode.SUBTRACT)

        pkt_neg_secs = [
            _hbeam_pocket_sketch(bd.Plane.YZ.offset(-12.8), L, inset=0.0, growth=growth),
            _hbeam_pocket_sketch(bd.Plane.YZ.offset(-2.8), L, inset=1.5, growth=growth),
        ]
        bd.add(bd.loft(pkt_neg_secs, ruled=True), mode=bd.Mode.SUBTRACT)

        # 1g. Machined spot-faced bolt-head (+Y) & nut (-Y) seating flats on rod & cap cheeks
        for sz in (+1, -1):
            # Rod side (+Y) spot-face clearing Y > +pad_y
            with bd.BuildSketch(bd.Plane.XZ.offset(-(pad_y + 18.0))):
                with bd.Locations((0.0, sz * bolt_z)):
                    bd.Circle(radius=9.5)
            bd.extrude(amount=18.0, mode=bd.Mode.SUBTRACT)

            # Cap side (-Y) spot-face clearing Y < -pad_y
            with bd.BuildSketch(bd.Plane.XZ.offset(pad_y)):
                with bd.Locations((0.0, sz * bolt_z)):
                    bd.Circle(radius=9.5)
            bd.extrude(amount=18.0, mode=bd.Mode.SUBTRACT)

            # Bolt through-bore across split line
            with bd.BuildSketch(bd.Plane.XZ.offset(-26.0)):
                with bd.Locations((0.0, sz * bolt_z)):
                    bd.Circle(radius=r_bolt + 0.15)
            bd.extrude(amount=52.0, mode=bd.Mode.SUBTRACT)

        # 1h. Big-end bearing bore + bearing shell tang locating pocket at Z = +r_big_bore
        with bd.BuildSketch(bd.Plane.YZ.offset(-w_big / 2.0 - 2.0)):
            bd.Circle(radius=r_big_bore)
        bd.extrude(amount=w_big + 4.0, mode=bd.Mode.SUBTRACT)

        with bd.BuildSketch(bd.Plane.YZ.offset(6.8)):
            with bd.Locations((0.0, r_big_bore + 0.5)):
                bd.Rectangle(4.6, 3.0)
        bd.extrude(amount=4.8, mode=bd.Mode.SUBTRACT)

        # 1i. Small-end bushing bore + top splash-lubrication oil hole
        with bd.BuildSketch(bd.Plane.YZ.offset(-w_small / 2.0 - 2.0)):
            with bd.Locations((L, 0.0)):
                bd.Circle(radius=r_small_bush_od)
        bd.extrude(amount=w_small + 4.0, mode=bd.Mode.SUBTRACT)

        with bd.BuildSketch(bd.Plane.XZ.offset(-(L + r_small_od + 2.0))):
            bd.Circle(radius=1.8)
        bd.extrude(amount=12.0, mode=bd.Mode.SUBTRACT)

    # Split master forging into distinct Rod (Y >= +0.15) & Cap (Y <= -0.15) solids
    with bd.BuildPart() as rod_half_bp:
        bd.add(master_bp.part)
        with bd.BuildSketch(bd.Plane.YZ.offset(-25.0)):
            with bd.Locations((-40.0 + split_half, 0.0)):
                bd.Rectangle(80.0, 120.0)
        bd.extrude(amount=50.0, mode=bd.Mode.SUBTRACT)
    rod_solid = label_shape(rod_half_bp.part, f"conrod_forging_{part_number}", Palette.FORGED_STEEL)

    with bd.BuildPart() as cap_half_bp:
        bd.add(master_bp.part)
        with bd.BuildSketch(bd.Plane.YZ.offset(-25.0)):
            with bd.Locations((110.0 - split_half, 0.0)):
                bd.Rectangle(220.0, 120.0)
        bd.extrude(amount=50.0, mode=bd.Mode.SUBTRACT)
    # The cap, its shell and its nuts stay on the crankpin when the rod and piston leave.
    cap_solid = with_role(label_shape(cap_half_bp.part, f"conrod_cap_{part_number}", Palette.FORGED_STEEL), "crankshaft")

    # --- 2. Split Tri-Metal Big-End Bearing Shells (Fig 7 item 4) ---
    # Shells stop short of the crankshaft's R4.6-4.8 crankpin root fillets (crankshaft.py cheeks):
    # bearing width <= crankpin width - 2 x 5.0 mm
    w_shell = min(w_big - 2.4, crankpin_width - 2.0 * 5.0)
    r_shell_od = r_big_bore - 0.03
    r_shell_id = r_pin_crank + 0.05
    with bd.BuildPart() as shell_master:
        bd.add(_chamfered_ring_x((0.0, 0.0), r_shell_od, w_shell, chamfer=0.4))
        with bd.BuildSketch(bd.Plane.YZ.offset(-w_shell / 2.0 - 1.0)):
            bd.Circle(radius=r_shell_id)
        bd.extrude(amount=w_shell + 2.0, mode=bd.Mode.SUBTRACT)
        # Central internal oil distribution groove
        with bd.BuildSketch(bd.Plane.YZ.offset(-1.4)):
            bd.Circle(radius=r_shell_id + 0.5)
        bd.extrude(amount=2.8, mode=bd.Mode.SUBTRACT)
        # Subtle locating tang ears on upper & lower halves near parting edge (Z = +r_big_bore)
        for sy in (+1, -1):
            with bd.BuildSketch(bd.Plane.YZ.offset(7.2)):
                with bd.Locations((sy * 1.15, r_shell_od + 0.4)):
                    bd.Rectangle(1.8, 2.4)
            bd.extrude(amount=4.0)

    shell_children: list[bd.Shape] = []
    for lbl, y_cut_center, y_cut_span in [
        ("conrod_bearing_shell_rod", -30.0 + split_half, 60.0),
        ("conrod_bearing_shell_cap", +30.0 - split_half, 60.0),
    ]:
        with bd.BuildPart() as sh_bp:
            bd.add(shell_master.part)
            with bd.BuildSketch(bd.Plane.YZ.offset(-w_shell / 2.0 - 2.0)):
                with bd.Locations((y_cut_center, 0.0)):
                    bd.Rectangle(y_cut_span, 80.0)
            bd.extrude(amount=w_shell + 4.0, mode=bd.Mode.SUBTRACT)
        shell = label_shape(sh_bp.part, lbl, Palette.BEARING_SHELL)
        shell_children.append(with_role(shell, "crankshaft") if lbl.endswith("_cap") else shell)

    # --- 3. Bronze Small-End Piston Pin Bushing (LW-13923) ---
    with bd.BuildPart() as bush_bp:
        bd.add(_chamfered_ring_x((L, 0.0), r_small_bush_od - 0.02, w_small, chamfer=0.45))
        with bd.BuildSketch(bd.Plane.YZ.offset(-w_small / 2.0 - 1.0)):
            with bd.Locations((L, 0.0)):
                bd.Circle(radius=r_small_id + 0.03)
        bd.extrude(amount=w_small + 2.0, mode=bd.Mode.SUBTRACT)
        # Matching splash oil-hole at top of bushing
        with bd.BuildSketch(bd.Plane.XZ.offset(-(L + r_small_bush_od + 1.0))):
            bd.Circle(radius=1.6)
        bd.extrude(amount=6.0, mode=bd.Mode.SUBTRACT)
    bush_solid = label_shape(bush_bp.part, "conrod_small_end_bushing_LW13923", Palette.BEARING_BRONZE)

    # --- 4. Two 3/8-24 Connecting Rod Bolts & Copper-Bronze Nuts (74646 / LW-12186) ---
    children: list[bd.Shape] = [rod_solid, cap_solid, *shell_children, bush_solid]
    washer_h = 1.6
    nut_h = 7.6
    bolt_tip_y = -(pad_y + washer_h + nut_h + 2.5)  # ~2.5 mm threaded tip beyond nut (real photo!)
    for idx, sz in enumerate((+1, -1), 1):
        # Bolt shank along Y from spot-face (+pad_y) cleanly past nut (-28.2 mm)
        shank_len = pad_y - bolt_tip_y
        shank_mid_y = 0.5 * (pad_y + bolt_tip_y)
        with bd.BuildPart() as bolt_bp:
            # Integral washer shoulder seated dead-flush on rod spot-face pad (+pad_y)
            with bd.Locations((0.0, pad_y + washer_h / 2.0, sz * bolt_z)):
                bd.Cylinder(radius=8.1, height=washer_h, rotation=(90, 0, 0))
            # Hex bolt head seated on washer shoulder
            head = hex_head(across_flats=14.3, height=6.6, chamfer_top=1.0)
            bd.add(head.rotate(bd.Axis.X, -90.0).moved(bd.Location((0.0, pad_y + washer_h, sz * bolt_z))))
            # Bolt shank + chamfered tip
            with bd.Locations((0.0, shank_mid_y, sz * bolt_z)):
                bd.Cylinder(radius=r_bolt, height=shank_len - 0.8, rotation=(90, 0, 0))
            with bd.Locations((0.0, bolt_tip_y + 0.4, sz * bolt_z)):
                bd.Cone(
                    bottom_radius=r_bolt,
                    top_radius=r_bolt - 0.8,
                    height=0.8,
                    rotation=(90, 0, 0),
                )
        children.append(label_shape(bolt_bp.part, f"conrod_bolt_{idx}", Palette.FASTENER_BLACK))

        # Copper-tinted flange nut on cap spot-face (-pad_y) — iconic detail from real 78030-S photo!
        with bd.BuildPart() as nut_bp:
            with bd.Locations((0.0, -(pad_y + washer_h / 2.0), sz * bolt_z)):
                bd.Cylinder(radius=8.1, height=washer_h, rotation=(90, 0, 0))
            nut = hex_head(across_flats=14.3, height=nut_h, chamfer_top=1.2)
            bd.add(nut.rotate(bd.Axis.X, 90.0).moved(bd.Location((0.0, -(pad_y + washer_h), sz * bolt_z))))
            # Central threaded bore so dark steel bolt tip projects cleanly through nut
            with bd.Locations((0.0, -(pad_y + (washer_h + nut_h) / 2.0), sz * bolt_z)):
                bd.Cylinder(radius=r_bolt + 0.08, height=washer_h + nut_h + 2.0, rotation=(90, 0, 0), mode=bd.Mode.SUBTRACT)
        children.append(with_role(label_shape(nut_bp.part, f"conrod_nut_{idx}_74646", Palette.COPPER_GASKET),
                                  "crankshaft"))

    return bd.Compound(label=f"conrod_assembly_{part_number}", children=children)


def _build_split_piston_ring(
    r_in: float,
    r_out: float,
    y_center: float,
    height: float,
    stagger_deg: float,
    oil_control: bool = False,
) -> bd.Part:
    """Build a profiled piston ring with a crisp ~1.3 mm radial split end gap staggered 120 deg."""
    hh = height / 2.0
    gap_w = 1.35

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            if not oil_control:
                # Compression ring with crisp outer running-edge chamfers
                c = 0.32
                pts = [
                    (r_in, y_center - hh),
                    (r_out - c, y_center - hh),
                    (r_out, y_center - hh + c),
                    (r_out, y_center + hh - c),
                    (r_out - c, y_center + hh),
                    (r_in, y_center + hh),
                ]
            else:
                # Dual-rail chamfered oil-control ring with recessed central oil channel
                c = 0.28
                rail_h = height * 0.27
                r_ch = r_out - 1.45
                pts = [
                    (r_in, y_center - hh),
                    (r_out - c, y_center - hh),
                    (r_out, y_center - hh + c),
                    (r_out, y_center - hh + rail_h - c),
                    (r_out - c, y_center - hh + rail_h),
                    (r_ch, y_center - hh + rail_h),
                    (r_ch, y_center + hh - rail_h),
                    (r_out - c, y_center + hh - rail_h),
                    (r_out, y_center + hh - rail_h + c),
                    (r_out, y_center + hh - c),
                    (r_out - c, y_center + hh),
                    (r_in, y_center + hh),
                ]
            bd.Polygon(*pts, align=None)
        # Full 360-deg revolve keeps exact circular OCCT bounding box (no diagonal BBox inflation)
        bd.revolve(axis=bd.Axis.Z)

        # Cut crisp parallel-walled radial end-gap slot at `stagger_deg`
        ang = math.radians(stagger_deg)
        r_mid = 0.5 * (r_in + r_out)
        rad_len = (r_out - r_in) + 6.0
        slot = bd.Box(rad_len, gap_w, height + 2.0, mode=bd.Mode.PRIVATE).rotate(
            bd.Axis.Z, stagger_deg
        ).moved(bd.Location((r_mid * math.cos(ang), r_mid * math.sin(ang), y_center)))
        bd.add(slot, mode=bd.Mode.SUBTRACT)

    # Align piston axis (+Z -> +Y)
    return bp.part.rotate(bd.Axis.X, -90.0)


# ---------------------------------------------------------------------------
# Variant piston and rod values (plain tuples, so `@memo` can key them by value)
# ---------------------------------------------------------------------------

# (od_skirt, od_crown, compression_height, height, pin_bore, pin_dia, pin_id, bore, ring_belt_height)
PistonValues = tuple[float, float, float, float, float, float, float, float, float]
_PISTON_FIELDS = (
    "piston_od_skirt", "piston_od_crown", "piston_compression_height", "piston_height",
    "piston_pin_bore", "piston_pin_dia", "piston_pin_id", "bore",
)
# The 8.5:1 piston and its oil-regulating ring (IO-320-B1A and O-320-D2J).
B1A_PISTON_PART_NUMBER = "14D23912"
B1A_OIL_RING_PART_NUMBER = "14H29884"


def _pick(spec, name: str) -> float:
    """A variant's value, or the IO-320-B1A's when its spec does not claim one."""
    return float(getattr(spec, name, getattr(S_B1A, name)))


def piston_values(spec=S_B1A) -> PistonValues:
    """Piston values of a variant (`compression_height` is the pin-centre-to-crown distance that sets the ratio).

    The last value places the ring belt: `piston_ring_belt_height`, the pin-centre height the three grooves are laid
    out from. A spec that does not claim it lays them out from its own crown (as the 14D23912 does); a low-compression
    piston that keeps the 14D23912's rings claims the 14D23912's height, so only its top land is shorter.
    """
    values = tuple(_pick(spec, name) for name in _PISTON_FIELDS)
    ring_belt = float(getattr(spec, "piston_ring_belt_height", values[2]))
    return (*values, ring_belt)  # type: ignore[return-value]


def piston_part_number(interfaces=I) -> str:
    """The piston a variant fits: its interfaces' `PISTON_PART_NUMBER`, else the B1A's 14D23912."""
    return str(getattr(interfaces, "PISTON_PART_NUMBER", B1A_PISTON_PART_NUMBER))


def oil_ring_part_number(interfaces=I) -> str:
    """The oil ring a variant fits: its interfaces' `OIL_RING_PART_NUMBER`, else the B1A's 14H29884."""
    return str(getattr(interfaces, "OIL_RING_PART_NUMBER", B1A_OIL_RING_PART_NUMBER))


_B1A_PISTON: PistonValues = piston_values(S_B1A)


@memo
def build_piston_unit(
    piston: PistonValues = _B1A_PISTON,
    part_number: str = B1A_PISTON_PART_NUMBER,
    oil_ring: str = B1A_OIL_RING_PART_NUMBER,
) -> bd.Compound:
    """Build one Lycoming forged piston + 3 rings + wrist pin + plugs (default: 8.5:1 14D23912).

    Centered on wrist pin axis at (0, 0, 0), crown facing +Y (`piston_compression_height`).
    `piston` comes from `piston_values(spec)`; a low-compression piston is a smaller compression height.
    """
    od_skirt, od_crown, h_comp, height, pin_bore, pin_dia, pin_id, bore, h_belt = piston
    r_skirt = od_skirt / 2.0                # 64.884 mm
    r_crown = od_crown / 2.0                # 64.503 mm
    h_skirt = height - h_comp               # 39.0 mm (pin center -> skirt bottom); h_comp 43.0 mm pin -> crown
    r_pin_bore = pin_bore / 2.0             # 14.289 mm
    r_pin_od = pin_dia / 2.0                # 14.280 mm
    r_pin_id = pin_id / 2.0                 # 7.188 mm

    # Ring groove Y positions relative to wrist pin (Y=0)
    groove_ys = [h_belt - 9.0, h_belt - 16.0, h_belt - 24.0]  # 34.0, 27.0, 19.0 mm
    groove_hs = [2.4, 2.4, 4.8]             # 2 compression rings + 1 wider oil control ring
    groove_depth = 5.4

    # --- 1. Revolved Forged Piston Blank (chamfered crown, top land relief, tapered skirt) ---
    with bd.BuildPart() as pist_bp:
        with bd.BuildSketch(bd.Plane.XZ):
            pts = [
                # The 14D23912 supplier photo shows a continuous, apparently flat crown.
                (0.0, h_comp),
                (r_crown - 1.8, h_comp),
                # Crisp 1.8 mm x 45 deg chamfered crown edge
                (r_crown, h_comp - 1.8),
                # Ring belt (crown land -> oil ring land)
                (r_crown, h_belt - 26.5),
                # Smooth transition to full thrust skirt OD
                (r_skirt, h_belt - 28.5),
                (r_skirt, -h_skirt + 1.2),
                # Bottom skirt edge chamfer
                (r_skirt - 1.2, -h_skirt),
                (r_skirt - 6.8, -h_skirt),
                (r_skirt - 8.6, h_comp - 15.0),
                # Thick solid crown underside (12.5 mm crown wall, never breached by valve reliefs!)
                (r_skirt - 14.0, h_comp - 12.5),
                (0.0, h_comp - 12.5),
            ]
            bd.Polygon(*pts, align=None)
        bd.revolve(axis=bd.Axis.Z)

    piston_body = pist_bp.part.rotate(bd.Axis.X, -90.0)

    # --- 2. Add Solid Forged Cheek Webs & Buttressed Pin Bosses, Then Machine Features ---
    cheek_x = 50.5                          # Recessed wrist-pin side flat X coordinate
    with bd.BuildPart() as pmod:
        bd.add(piston_body)

        # Solid buttressed wrist-pin bosses tied upward into the piston crown underside
        with bd.BuildSketch(bd.Plane.YZ.offset(-56.0)):
            bd.Circle(radius=21.2)
            with bd.Locations((14.0, 0.0)):
                bd.RectangleRounded(32.0, 35.0, radius=6.0)
        bd.extrude(amount=112.0)

        # Solid forged wrist-pin cheek backing webs on +X and -X (|X| >= 36.0 mm)
        # Ensures recessed side flats and twin sculpted lightening pockets have a solid back wall!
        for sx in (+1, -1):
            x_start = 36.0 if sx > 0 else -66.0
            with bd.BuildSketch(bd.Plane.YZ.offset(x_start)):
                with bd.Locations((-5.5, 0.0)):
                    bd.Rectangle(67.0, 108.0)
            bd.extrude(amount=30.0)

        # Trim interior bosses & cheek webs strictly inside outer skirt envelope
        with bd.BuildSketch(bd.Plane.XZ.offset(-(h_comp + 1.0))):
            bd.Circle(radius=r_skirt + 40.0)
            bd.Circle(radius=r_skirt, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=height + 2.0, mode=bd.Mode.SUBTRACT)

        # Keep bottom skirt cleanly trimmed at -h_skirt
        with bd.BuildSketch(bd.Plane.XZ.offset(h_skirt)):
            bd.Circle(radius=r_skirt + 40.0)
        bd.extrude(amount=15.0, mode=bd.Mode.SUBTRACT)

        # Central cavity for connecting rod small-end strictly BELOW crown underside (top at Y=+25.5)
        # Width = 37.0 mm (clears 32.0 mm small-end by 2.5 mm/side)
        with bd.BuildSketch(bd.Plane.YZ.offset(-18.5)):
            with bd.Locations((-9.5, 0.0)):
                bd.RectangleRounded(70.0, 98.0, radius=18.0)
        bd.extrude(amount=37.0, mode=bd.Mode.SUBTRACT)

        # Cut 3 circumferential piston ring grooves
        for gy, gh in zip(groove_ys, groove_hs):
            with bd.BuildSketch(bd.Plane.XZ.offset(-(gy + gh / 2.0))):
                bd.Circle(radius=r_skirt + 2.0)
                bd.Circle(radius=r_crown - groove_depth, mode=bd.Mode.SUBTRACT)
            bd.extrude(amount=gh, mode=bd.Mode.SUBTRACT)

        # Radial oil-return drain holes around the hollow thrust-skirt arcs of the oil-ring groove
        oil_y = groove_ys[2]
        for ang_deg in (60.0, 76.0, 104.0, 120.0, -60.0, -76.0, -104.0, -120.0):
            ang = math.radians(ang_deg)
            ux, uz = math.cos(ang), math.sin(ang)
            r_mid = r_crown - groove_depth - 2.0
            cyl_rot = bd.Cylinder(
                radius=1.35, height=14.0, mode=bd.Mode.PRIVATE
            ).rotate(
                bd.Axis.Y, math.degrees(math.atan2(ux, uz))
            ).moved(bd.Location((r_mid * ux, oil_y, r_mid * uz)))
            bd.add(cyl_rot, mode=bd.Mode.SUBTRACT)

        # Twin circular valve relief pockets on piston crown (drafted chamfered rim, depth 2.8 mm)
        for sz in (+1, -1):
            with bd.BuildPart() as vr_bp:
                with bd.BuildSketch(bd.Plane.XZ.offset(-(h_comp + 0.6))):
                    with bd.Locations((0.0, sz * 27.2)):
                        bd.Circle(radius=23.6)
                with bd.BuildSketch(bd.Plane.XZ.offset(-(h_comp - 2.8))):
                    with bd.Locations((0.0, sz * 27.2)):
                        bd.Circle(radius=22.6)
                bd.loft(ruled=True)
            bd.add(vr_bp.part, mode=bd.Mode.SUBTRACT)

        # Authentic curved bottom skirt relief arch on ±X wrist-pin flanks
        # (Legacy relief retained provisionally; compare against a 14D23912 piston.)
        for sx in (+1, -1):
            with bd.BuildSketch(bd.Plane.XY.offset(-70.0)):
                with bd.BuildLine():
                    p0 = (sx * 20.0, -h_skirt - 1.0)
                    p1 = (sx * 26.5, -h_skirt + 2.5)
                    p2 = (sx * 33.5, -26.5)
                    p3 = (sx * 36.5, -25.2)
                    p4 = (sx * 70.0, -25.2)
                    p5 = (sx * 70.0, -h_skirt - 12.0)
                    p6 = (sx * 20.0, -h_skirt - 12.0)
                    bd.Spline([p0, p1, p2, p3])
                    bd.Polyline(p3, p4, p5, p6, p0)
                bd.make_face()
            bd.extrude(amount=140.0, mode=bd.Mode.SUBTRACT)

        # Authentic recessed wrist-pin cheek panels on +X and -X flanks below oil ring groove
        for sx in (+1, -1):
            with bd.BuildPart() as cheek_bp:
                if sx > 0:
                    x_in, x_out = cheek_x, 72.0
                else:
                    x_in, x_out = -cheek_x, -72.0
                with bd.BuildSketch(bd.Plane.YZ.offset(x_in)):
                    with bd.Locations((-15.5, 0.0)):
                        bd.RectangleRounded(58.0, 90.0, radius=14.0)
                with bd.BuildSketch(bd.Plane.YZ.offset(x_out)):
                    with bd.Locations((-15.5, 0.0)):
                        bd.RectangleRounded(62.0, 96.0, radius=15.0)
                bd.loft(ruled=True)
            bd.add(cheek_bp.part, mode=bd.Mode.SUBTRACT)

            # Double-windowed sculpted blind oval lightening pockets flanking the wrist-pin bore
            # (Legacy skirt window profile retained as a reconstruction.)
            for sz in (+1, -1):
                with bd.BuildPart() as win_bp:
                    x_floor = sx * 41.5   # 9.0 mm deep blind pocket; 5.5 mm solid back wall!
                    x_face = sx * (cheek_x + 1.5)
                    with bd.BuildSketch(bd.Plane.YZ.offset(x_floor)):
                        with bd.Locations((-6.5, sz * 28.5)):
                            bd.RectangleRounded(21.5, 12.8, radius=5.4)
                    with bd.BuildSketch(bd.Plane.YZ.offset(x_face)):
                        with bd.Locations((-6.5, sz * 28.5)):
                            bd.RectangleRounded(26.5, 17.6, radius=7.6)
                    bd.loft(ruled=True)
                bd.add(win_bp.part, mode=bd.Mode.SUBTRACT)

        # Through wrist-pin bore along X + subtle chamfered cheek lead-in
        with bd.BuildSketch(bd.Plane.YZ.offset(-70.0)):
            bd.Circle(radius=r_pin_bore)
        bd.extrude(amount=140.0, mode=bd.Mode.SUBTRACT)

        for sx in (+1, -1):
            with bd.BuildPart() as ch_bp:
                with bd.BuildSketch(bd.Plane.YZ.offset(sx * (cheek_x - 0.8))):
                    bd.Circle(radius=r_pin_bore)
                with bd.BuildSketch(bd.Plane.YZ.offset(sx * (cheek_x + 0.6))):
                    bd.Circle(radius=r_pin_bore + 1.0)
                bd.loft(ruled=True)
            bd.add(ch_bp.part, mode=bd.Mode.SUBTRACT)

    piston_solid = label_shape(pmod.part, f"piston_forged_{part_number}", Palette.PISTON_ALUMINUM)
    children: list[bd.Shape] = [piston_solid]

    # --- 3. Three Split Piston Rings (Staggered 120° Apart, Fig 7 items 8 & 9) ---
    stagger_angles = (25.0, 145.0, 265.0)
    for idx, (gy, gh, stag) in enumerate(zip(groove_ys, groove_hs, stagger_angles), 1):
        ring_part = _build_split_piston_ring(
            r_in=r_crown - groove_depth + 0.65,
            r_out=bore / 2.0,
            y_center=gy,
            height=gh - 0.32,
            stagger_deg=stag,
            oil_control=(idx == 3),
        )
        children.append(label_shape(ring_part, f"piston_ring_{idx}_{oil_ring if idx == 3 else '74241'}", Palette.PISTON_RING))

    # --- 4. Hollow Steel Wrist Pin (Ø28.56 OD × Ø14.38 ID × 98 mm long, Fig 7 item 6) ---
    pin_len = 98.0
    hp = pin_len / 2.0
    with bd.BuildPart() as pin_bp:
        with bd.BuildSketch(bd.Plane.XZ):
            pts = [
                (r_pin_id + 0.6, -hp),
                (r_pin_od - 0.8, -hp),
                (r_pin_od, -hp + 0.8),
                (r_pin_od, +hp - 0.8),
                (r_pin_od - 0.8, +hp),
                (r_pin_id + 0.6, +hp),
                (r_pin_id, +hp - 0.6),
                (r_pin_id, -hp + 0.6),
            ]
            bd.Polygon(*pts, align=None)
        bd.revolve(axis=bd.Axis.Z)
    pin_solid = pin_bp.part.rotate(bd.Axis.Y, 90.0)
    children.append(label_shape(pin_solid, "piston_wrist_pin", Palette.MACHINED_STEEL))

    # --- 5. Two Chamfered Aluminum Wrist-Pin End Plugs (PC-303 Fig. 18 item 8) ---
    r_shank = r_pin_id - 0.05
    r_head = r_pin_od - 0.12
    for idx, sx in enumerate((+1, -1), 1):
        with bd.BuildPart() as plug_bp:
            with bd.BuildSketch(bd.Plane.XZ):
                with bd.BuildLine():
                    # Built along +Z from Z = hp - 10.0 to dome apex Z = 62.6 (< r_skirt = 64.88)
                    p0 = (0.0, hp - 10.0)
                    p1 = (r_shank - 0.8, hp - 10.0)
                    p2 = (r_shank, hp - 9.2)
                    p3 = (r_shank, hp)
                    p4 = (r_head - 0.5, hp)
                    p5 = (r_head, hp + 0.5)
                    p6 = (r_head, hp + 6.2)
                    # Revolved bevels preserve the provisional dome envelope on STEP round-trip.
                    p7 = (10.8, 59.5)
                    p8 = (5.5, 61.7)
                    p_apex = (0.0, 62.6)
                    bd.Polyline(p0, p1, p2, p3, p4, p5, p6, p7, p8, p_apex, p0)
                bd.make_face()
            bd.revolve(axis=bd.Axis.Z)
        plug_solid = plug_bp.part.rotate(bd.Axis.Y, 90.0 if sx > 0 else -90.0)
        children.append(label_shape(plug_solid, f"piston_pin_plug_{idx}", Palette.CAST_ALUMINUM))

    return bd.Compound(label=f"piston_assembly_{part_number}", children=children)


def conrod_parts(rod: RodValues, part_number: str) -> list[bd.Shape]:
    """The solids of `build_conrod_unit`, in its order."""
    return list(build_conrod_unit(rod, part_number).children)


def piston_parts(piston: PistonValues, part_number: str, oil_ring: str) -> list[bd.Shape]:
    """The solids of `build_piston_unit`, in its order."""
    return list(build_piston_unit(piston, part_number, oil_ring).children)


def build_piston_rod_at_cylinder(
    cyl_number: int,
    global_crank_deg: float = 0.0,
    *,
    variant=None,
) -> bd.Compound:
    """Place connecting rod + piston for `cyl_number` at exact 4-stroke crank angle.

    `variant` (an `EngineVariant`) supplies the cylinder stations (with their crank radius), rotation sense, connecting
    rod and piston; a value its spec does not claim is the IO-320-B1A's. With none it builds the IO-320-B1A.
    """
    iface = I if variant is None else variant.interfaces
    sp = S_B1A if variant is None else variant.spec
    conrod_length = _pick(sp, "conrod_length")
    st = iface.CYLINDERS[cyl_number]
    # Exact crankpin coordinates at `global_crank_deg`, rotated exactly like the crankshaft
    # (crankshaft.build_crankshaft: rotate about +X by I.CRANK_ROTATION_SIGN * crank_deg,
    # i.e. clockwise viewed from the rear per 60294-7 sec. 1-8).
    # At global_crank_deg = 0: crankpin is at st.crankpin_vec_yz = (py0, pz0)
    py0, pz0 = st.crankpin_vec_yz
    ang_rot = math.radians(iface.CRANK_ROTATION_SIGN * global_crank_deg)
    pin_y = py0 * math.cos(ang_rot) - pz0 * math.sin(ang_rot)
    pin_z = py0 * math.sin(ang_rot) + pz0 * math.cos(ang_rot)

    # Wrist pin sits strictly on the cylinder bank axis (Z = 0, Y = bank_sign * dist)
    # Compute exact wrist_y from crankpin (pin_y, pin_z) and rod length L:
    dz = -pin_z
    dy_mag = math.sqrt(max(conrod_length**2 - dz**2, 1.0))
    wrist_y = pin_y + st.bank_sign * dy_mag
    wrist_z = 0.0

    # Rod angle in YZ plane from crankpin -> wrist pin (local rod points along +Y)
    rod_angle_deg = math.degrees(math.atan2(wrist_z - pin_z, wrist_y - pin_y))

    rod = bd.Compound(children=shared(conrod_parts, rod_values(sp), rod_part_number(iface))).rotate(bd.Axis.X, rod_angle_deg).moved(
        bd.Location((st.x, pin_y, pin_z))
    )
    rod.label = f"cyl{cyl_number}_conrod"
    with_motion(with_role(rod, "piston", str(cyl_number)), "rod", str(cyl_number))

    # Piston crown faces +Y for left bank (+1) and -Y for right bank (-1)
    piston = bd.Compound(children=shared(
        piston_parts, piston_values(sp), piston_part_number(iface), oil_ring_part_number(iface)))
    if st.bank_sign < 0:
        piston = piston.rotate(bd.Axis.X, 180.0)
    piston = piston.moved(bd.Location((st.x, wrist_y, wrist_z)))
    piston.label = f"cyl{cyl_number}_piston"
    with_motion(with_role(piston, "piston", str(cyl_number)), "piston", str(cyl_number))

    return bd.Compound(label=f"cyl{cyl_number}_piston_rod", children=[rod, piston])


@model
def piston_rod_unit():
    """Single Connecting Rod + Piston Assembly (for detailed inspection)."""
    rod = build_conrod_unit()
    piston = build_piston_unit().moved(bd.Location((0.0, S.conrod_length, 0.0)))
    return bd.Compound(label="io320_b1a_piston_rod_unit", children=[rod, piston])


@model
def cranktrain():
    """Complete IO-320-B1A Cranktrain (Crankshaft + all 4 Pistons & Rods at 30 deg)."""
    from families.lycoming_parallel_valve.cranktrain.crankshaft import build_crankshaft

    crank_deg = 30.0
    children: list[bd.Shape] = [build_crankshaft(crank_deg)]
    for cyl_no in (1, 2, 3, 4):
        children.append(build_piston_rod_at_cylinder(cyl_no, crank_deg))
    return bd.Compound(label="io320_b1a_cranktrain", children=children)


if __name__ == "__main__":
    piston_rod_unit()
    cranktrain()
