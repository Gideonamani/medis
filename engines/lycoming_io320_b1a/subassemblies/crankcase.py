"""Lycoming IO-320-B1A Wide-Deck Crankcase (P/N LW-13810), Camshaft (P/N 76098),
and Rear Timing / Idler Gear Train (P/N 74996).

High-fidelity organic sand-cast sculpture grounded in PC-O-320-B1A Fig. 2 & Fig. 5,
60297-31 Fig. 7-5, SSP-1776-5 Ref 500, and real 4-cylinder Lycoming wide-deck hardware:
  - Vertically split cast-aluminum Left (+Y) and Right (-Y) halves on Y = 0
  - Smooth multi-station lofted nose transition (X = -88 -> -12 mm) into a revolved
    chamfered front oil-seal flange (X = -12 -> 0 mm) with recessed seal counterbore
  - Sculpted sloped top nose-seam ridge with 2 clamp-bolt bosses at NOSE_SPINE_BOLT_XZS
  - Smoothly blended cast lower-front starter/alternator mounting gusset & pad
  - Smooth arched circular-dome barrel with machined raised split-seam flange, 6 scalloped
    clamp-bolt ears at TOP_SPINE_BOLT_XS, and hex through-bolts with hollow hex nuts
  - 4 raised wide-deck octagonal cylinder mounting pad islands (|Y| = 108 mm) rising
    proud above recessed cast webbing bays and bulkhead stiffening ribs
  - 32 cylinder hold-down studs (4x 1/2" + 4x 3/8" per cylinder) seated in tapped bores
  - 8 tapered cast pushrod shroud & hydraulic tappet bosses with underside gussets
    and chamfered seal counterbores
  - 3 internal main bearing bulkheads (Front Ø65.19 mm, Center & Rear Ø68.25 mm) plus
    generous R = 32 mm camshaft lobe relief pockets across both crank bays (zero overlap)
  - Wide bottom oil-sump mating flange (Z = -104 mm) with perimeter bolt holes
  - Raised rear accessory mating flange arch (Z peaking ~+183 mm) cradling the camshaft
    gear silhouette, with perimeter bolt bosses and tapered cast ribs into 4 No. 2
    dynafocal rear engine mount lugs
  - Right-rear oil filler / dipstick boss behind Cyl #3
  - Authentic PC-O-320-B1A Fig. 5 rear gear train: 48-tooth camshaft gear with recessed
    dish, stepped hub, tachometer cross-slot & drive stub, plus dual 26-tooth crankshaft
    idler gears (74996) on flanged shafts with bronze bushings and mounting bolts
"""

from __future__ import annotations

import math
import build123d as bd
from cad import model
from cad.build123d import memo

from core.materials import Palette
from core.primitives import (
    bolt_circle_points,
    hex_bolt_with_washer,
    hex_head,
    label_shape,
    threaded_stud,
)
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S

try:
    from engines.lycoming_io320_b1a.subassemblies import camshaft as _ext_camshaft
except ImportError:
    _ext_camshaft = None

SYSTEM_TAG = "core_structure"

# Exact rear idler shaft flange bolt-ear offsets (clears R_tip = 40.93 mm gear + washer cleanly)
_IDLER_FLANGE_EAR_DY = 9.0
_IDLER_FLANGE_EAR_DZ = 50.0

# 3 downward-projecting black front-bottom studs (PC-O-320-B1A Fig 2 items 6 & 7):
# (name, x_mm, y_mm, diameter_mm, protrusion_mm)
_FRONT_BOTTOM_STUD_FULL_SPECS: tuple[tuple[str, float, float, float, float], ...] = (
    ("front_bottom_stud_6a", -66.0, +46.0, 8.0, 18.0),
    ("front_bottom_stud_6b", -42.0, +34.0, 8.0, 18.0),
    ("front_bottom_stud_7", -30.0, -24.0, 9.5, 25.0),
)
_FRONT_BOTTOM_STUD_SPECS: tuple[tuple[float, float, float], ...] = tuple(
    (sx, sy, dia) for _, sx, sy, dia, _ in _FRONT_BOTTOM_STUD_FULL_SPECS
)



def _arched_dome_sketch(
    half_y: float,
    z_arch: float,
    z_bot: float,
    r_chine: float,
) -> None:
    """Populate active BuildSketch with a C1-smooth circular-dome arch + rounded lower chines.

    Top semicircle has radius `half_y` centered at (0, z_arch), peaking at z_arch + half_y,
    and is strictly tangent to the vertical side walls at |Y| = half_y.
    """
    with bd.Locations((0.0, z_arch)):
        bd.Circle(radius=half_y)
    cy = max(half_y - r_chine, 0.5)
    cz = z_bot + r_chine
    with bd.Locations((+cy, cz), (-cy, cz)):
        bd.Circle(radius=r_chine)
    bd.make_hull()


def _build_organic_barrel(x_rear: float, x_front: float) -> bd.Part:
    """Extrude the smooth circular-arch crankcase barrel (recessed |Y| = 98 mm, crown Z = +152)."""
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear)):
            _arched_dome_sketch(half_y=98.0, z_arch=54.0, z_bot=I.SUMP_FLANGE_Z, r_chine=14.0)
        bd.extrude(amount=x_front - x_rear)
    return bp.part


def _build_lofted_nose(x_barrel_front: float = -88.0) -> bd.Part:
    """Multi-station smooth bd.loft() from the arched crankcase barrel to the circular nose collar."""
    # Stations: (x_mm, half_y, z_arch, z_bot, r_chine)
    # Top crown = z_arch + half_y: 152 -> 124 -> 94 -> 69 -> 54 mm (smoothly slopes over nose bolts)
    stations = [
        (x_barrel_front, 98.0, 54.0, I.SUMP_FLANGE_Z, 14.0),
        (-68.0, 86.0, 38.0, -88.0, 24.0),
        (-48.0, 71.0, 23.0, -70.0, 34.0),
        (-28.0, 59.0, 10.0, -57.0, 44.0),
    ]
    with bd.BuildPart() as bp:
        for sx, hy, za, zb, rc in stations:
            with bd.BuildSketch(bd.Plane.YZ.offset(sx)):
                _arched_dome_sketch(half_y=hy, z_arch=za, z_bot=zb, r_chine=rc)
        with bd.BuildSketch(bd.Plane.YZ.offset(-12.0)):
            bd.Circle(radius=54.0)
        bd.loft()
    return bp.part


def _build_revolved_nose_seal_flange() -> bd.Part:
    """Revolved chamfered front oil-seal nose flange (X = -12 -> 0 mm) with smooth lip & counterbore."""
    profile_pts = [
        (-12.0, 31.0),
        (-12.0, 54.0),
        (-9.5, 56.8),
        (-3.0, 56.8),
        (0.0, 53.8),      # Crisp 3 mm x 45 deg nose chamfer
        (0.0, 43.2),      # Front oil-seal face land
        (-1.4, 42.0),     # Seal bore lead-in chamfer
        (-12.0, 42.0),    # Recessed oil-seal counterbore wall
    ]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*profile_pts, align=None)
        bd.revolve(axis=bd.Axis.X, revolution_arc=360.0)
    return bp.part


def _build_sloped_nose_spine_ridge() -> bd.Part:
    """Sculpted sloped top nose-seam ridge + 2 tapered clamp-bolt ears at NOSE_SPINE_BOLT_XZS."""
    rib_pts = [
        (-92.0, 118.0),
        (-92.0, 156.0),
        (-84.0, 155.0),
        (-64.0, 125.0),
        (-32.0, 84.0),
        (-14.0, 56.5),
        (-14.0, 46.0),
        (-64.0, 82.0),
    ]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ.offset(-10.5)):
            bd.Polygon(*rib_pts, align=None)
        bd.extrude(amount=21.0)

        for bx, bz in I.NOSE_SPINE_BOLT_XZS:
            for sign in (-1.0, +1.0):
                ear = (
                    bd.Cone(bottom_radius=13.8, top_radius=10.5, height=20.0, mode=bd.Mode.PRIVATE)
                    .rotate(bd.Axis.X, -90.0 * sign)
                    .moved(bd.Location((bx, sign * 10.0, bz)))
                )
                bd.add(ear)
    return bp.part


def _build_front_bottom_extension() -> bd.Part:
    """Authentic cast front-bottom sump/starter mounting extension (PC-O-320-B1A Fig 2 items 6 & 7).

    Replaces the crude nose-bottom cylinder with a tapered trapezoidal cast extension
    (X = -94 to -22 mm) flush with the oil-sump mating plane (Z = -104 mm), smoothly lofted
    into the lower curved flanks of the front nose, with scalloped stud bosses and a recessed
    cast underside pocket divided by a central split-seam stiffening rib.
    """
    z_sump = I.SUMP_FLANGE_Z  # -104.0 mm
    flange_pts = [
        (-94.0, +99.5),
        (-70.0, +60.0),
        (-24.0, +38.0),
        (-24.0, -38.0),
        (-70.0, -60.0),
        (-94.0, -99.5),
    ]
    upper_pts = [
        (-92.0, +78.0),
        (-68.0, +52.0),
        (-28.0, +32.0),
        (-28.0, -32.0),
        (-68.0, -52.0),
        (-92.0, -78.0),
    ]
    pocket_pts = [
        (-92.0, +64.0),
        (-68.0, +42.0),
        (-36.0, +24.0),
        (-36.0, -24.0),
        (-68.0, -42.0),
        (-92.0, -64.0),
    ]
    # Stud & bolt-ear locations along the tapered front-bottom rim
    rim_ears = [
        (-66.0, +46.0),
        (-66.0, -46.0),
        (-42.0, +34.0),
        (-42.0, -34.0),
        (-30.0, +24.0),
        (-30.0, -24.0),
    ]
    with bd.BuildPart() as bp:
        # 1. Contoured trapezoidal bottom mating flange (Z = -104 to -91 mm)
        with bd.BuildSketch(bd.Plane.XY.offset(z_sump)):
            bd.Polygon(*flange_pts, align=None)
            bd.fillet(bd.vertices(), radius=9.0)
            for ex, ey in rim_ears:
                with bd.Locations((ex, ey)):
                    bd.Circle(radius=9.2)
        bd.extrude(amount=13.0)

        # 2. Organic tapered cast skirt lofting smoothly up into the lower nose belly
        with bd.BuildPart() as skirt_bp:
            with bd.BuildSketch(bd.Plane.XY.offset(z_sump + 12.0)):
                bd.Polygon(*flange_pts, align=None)
                bd.fillet(bd.vertices(), radius=9.0)
            with bd.BuildSketch(bd.Plane.XY.offset(z_sump + 34.0)):
                bd.Polygon(*upper_pts, align=None)
                bd.fillet(bd.vertices(), radius=8.0)
            with bd.BuildSketch(bd.Plane.XY.offset(z_sump + 58.0)):
                with bd.Locations((-58.0, 0.0)):
                    bd.RectangleRounded(58.0, 56.0, radius=16.0)
            bd.loft()
        bd.add(skirt_bp.part)

        # 3. Recessed cast underside pocket (depth 22 mm) leaving a thin perimeter flange rim
        with bd.BuildSketch(bd.Plane.XY.offset(z_sump - 2.0)):
            bd.Polygon(*pocket_pts, align=None)
            bd.fillet(bd.vertices(), radius=7.0)
        bd.extrude(amount=24.0, mode=bd.Mode.SUBTRACT)

        # 4. Internal central split-seam stiffening rib inside the recessed front-bottom pocket
        with bd.BuildSketch(bd.Plane.XY.offset(z_sump + 10.0)):
            with bd.Locations((-62.0, 0.0)):
                bd.RectangleRounded(56.0, 10.0, radius=3.5)
        bd.extrude(amount=16.0)

        # 5. Subtle transverse stiffening rib dividing front-bottom pocket
        with bd.BuildSketch(bd.Plane.XY.offset(z_sump + 12.0)):
            with bd.Locations((-56.0, 0.0)):
                bd.RectangleRounded(8.0, 68.0, radius=3.0)
        bd.extrude(amount=14.0)

    return bp.part



def _wide_deck_pad_pts(scale_x: float = 1.0, scale_z: float = 1.0) -> list[tuple[float, float]]:
    """Octagonal wide-deck cylinder mounting pad perimeter enclosing all 8 studs + Ø140 spigot."""
    base = [
        (+74.0, -44.0),
        (+74.0, +44.0),
        (+64.0, +68.0),
        (+38.0, +84.0),
        (-38.0, +84.0),
        (-64.0, +68.0),
        (-74.0, +44.0),
        (-74.0, -44.0),
        (-64.0, -68.0),
        (-38.0, -84.0),
        (+38.0, -84.0),
        (+64.0, -68.0),
    ]
    return [(x * scale_x, z * scale_z) for x, z in base]


def _build_cylinder_pad_island(cx: float, bank_sign: int, deck_y: float) -> bd.Part:
    """Build a sculpted raised wide-deck octagonal cylinder pad island (|Y| = 108 mm) with draft."""
    pts_base = [(cx + dx, dz) for dx, dz in _wide_deck_pad_pts(1.04, 1.04)]
    pts_face = [(cx + dx, dz) for dx, dz in _wide_deck_pad_pts(1.00, 1.00)]

    # Anchor inner base at |Y| = 68 mm so forward-staggered Cyl #1 blends solidly into nose loft
    y_in = bank_sign * 68.0
    y_step = bank_sign * (deck_y - 5.0)
    y_face = bank_sign * deck_y

    with bd.BuildPart() as bp:
        # Wider sand-cast backing skirt from |Y| = 68 to 103 mm
        ylo1 = min(y_in, y_step)
        with bd.BuildSketch(bd.Plane.XZ.offset(-ylo1)):
            bd.Polygon(*pts_base, align=None)
            bd.fillet(bd.vertices(), radius=8.5)
        bd.extrude(amount=-abs(y_step - y_in))

        # Precision machined raised wide-deck island from |Y| = 103 to 108.0 mm
        ylo2 = min(y_step, y_face)
        with bd.BuildSketch(bd.Plane.XZ.offset(-ylo2)):
            bd.Polygon(*pts_face, align=None)
            bd.fillet(bd.vertices(), radius=7.0)
        bd.extrude(amount=-abs(y_face - y_step))
    return bp.part


def _build_tappet_boss(tx: float, bank_sign: int, deck_y: float) -> bd.Part:
    """Build a smoothly tapered conical pushrod-shroud / hydraulic tappet boss + underside gusset."""
    z_boss = I.TAPPET_BOSS_Z_END
    y_in = 46.0
    y_out = deck_y + 7.5
    h = y_out - y_in
    y_mid = 0.5 * (y_in + y_out)

    with bd.BuildPart() as bp:
        # Pure analytical tapered cone emerging cleanly from arched dome shoulder
        cone = (
            bd.Cone(bottom_radius=21.0, top_radius=15.8, height=h, mode=bd.Mode.PRIVATE)
            .rotate(bd.Axis.X, -90.0 * bank_sign)
            .moved(bd.Location((tx, bank_sign * y_mid, z_boss)))
        )
        bd.add(cone)

        # Subtle chamfered lip ring at outer seal face
        lip = (
            bd.Cone(bottom_radius=15.8, top_radius=14.6, height=1.8, mode=bd.Mode.PRIVATE)
            .rotate(bd.Axis.X, -90.0 * bank_sign)
            .moved(bd.Location((tx, bank_sign * (y_out + 0.9), z_boss)))
        )
        bd.add(lip)

        # Underside cast stiffening web connecting tappet barrel down into cylinder deck shoulder
        yg0 = bank_sign * 78.0
        yg1 = bank_sign * (deck_y - 2.0)
        with bd.BuildSketch(bd.Plane.XZ.offset(-min(yg0, yg1))):
            with bd.Locations((tx, z_boss - 14.0)):
                bd.RectangleRounded(12.0, 26.0, radius=4.5)
        bd.extrude(amount=-abs(yg1 - yg0))
    return bp.part


def _rear_flange_silhouette_sketch(inset: float = 0.0) -> None:
    """Populate active BuildSketch on Plane.YZ with the sculpted horseshoe/arched rear flange.

    Matches PC-O-320-B1A Fig 2 bottom view: arched top cradling the camshaft tunnel (Z ~ +182),
    gently waisted side flanks (~|Y| = 109 mm) flaring gracefully into the 4 corner mount ears,
    and bottom terminating at Z = SUMP_FLANGE_Z (-104 mm).
    """
    r_top = 79.0 - inset
    z_top_c = S.camshaft_z  # +106.0 -> crown at +185 - inset
    y_flank = 110.0 - inset
    z_bot = I.SUMP_FLANGE_Z + inset
    r_chine = max(14.0 - 0.4 * inset, 6.0)

    # Upper circular arch around camshaft + lower body hull
    with bd.Locations((0.0, z_top_c)):
        bd.Circle(radius=r_top)
    with bd.Locations((+(y_flank - 18.0), +64.0), (-(y_flank - 18.0), +64.0)):
        bd.Circle(radius=18.0)
    cy = max(y_flank - r_chine, 10.0)
    cz = z_bot + r_chine
    with bd.Locations((+cy, cz), (-cy, cz)):
        bd.Circle(radius=r_chine)
    bd.make_hull()


def _rib_capsule(p0: tuple[float, float], p1: tuple[float, float], radius: float) -> None:
    """Draw a smooth rounded-end cast rib capsule between two (y, z) points in active BuildSketch."""
    # Use a crisp rotated rectangle + end circles via Polygon/Circle union
    dy = p1[0] - p0[0]
    dz = p1[1] - p0[1]
    length = math.hypot(dy, dz)
    if length < 1e-4:
        with bd.Locations(p0):
            bd.Circle(radius=radius)
        return
    ang = math.degrees(math.atan2(dz, dy))
    my = 0.5 * (p0[0] + p1[0])
    mz = 0.5 * (p0[1] + p1[1])
    with bd.Locations((my, mz)):
        bd.Rectangle(length, 2.0 * radius, rotation=ang)
    with bd.Locations(p0, p1):
        bd.Circle(radius=radius)


def _build_rear_accessory_flange_and_transition(x_rear: float) -> bd.Part:
    """Build the deeply sculpted open-cavity rear accessory mating face (X = -438..-414 mm)
    and smooth transition into the barrel (-422..-415 mm), matching PC-O-320-B1A Fig 2 bottom view:
      - Thin contoured 15.5 mm perimeter accessory sealing rim with integrated bolt-hole bosses
      - Deep 23.5 mm open rear cast cavity (floor at X = -414.5 mm)
      - COMPLETELY OPEN lower rear arch (|Y| <= 63 mm, Z = -104 to -58 mm) into oil sump bay!
      - Proud central rear main bearing boss (R = 46.5 mm + stepped cast base) with chamfered mouth
      - Proud upper camshaft tunnel boss (R = 24.5 mm) flanked by oil-gallery plug boss (item 5)
        and twin upper oil pipe-plug bosses (items 13)
      - Raised machined kidney-shaped idler-shaft mounting pads flush at X = -438.0 mm
      - Radial cast stiffening rib network (vertical spine, mid-horizontal, upper & lower diagonals)
      - Integrated cast corner pockets for all 4 No. 2 dynafocal rear engine mounts (item 10)
        with recessed rear bushing counterbores and swept forward barrel gussets
    """
    # Perimeter bolt & dowel bosses aligned precisely onto the R=74.5 mm upper arch & |Y|=105 flanks
    bolt_boss_yz = [
        (+27.9, +175.1),   # Upper arch 68 deg (on R=74.5 pitch around (0, 106))
        (-27.9, +175.1),
        (+65.8, +141.0),   # Upper arch 28 deg
        (-65.8, +141.0),
        (+105.0, +56.0),   # Mid-upper flank
        (-105.0, +56.0),
        (+105.0, -14.0),   # Mid-lower flank
        (-105.0, -14.0),
        (+94.0, -94.5),    # Lower corner (Z_min = -103.0 >= SUMP_FLANGE_Z -104.0!)
        (-94.0, -94.5),
    ]
    dowel_yz = [
        (+49.8, +161.4),   # Alignment dowel bosses (Fig 2 item 9) at 48 deg on R=74.5 arch
        (-49.8, +161.4),
    ]
    oil_plug_13_yz = [
        (+60.0, +116.0),
        (-60.0, +116.0),
    ]
    oil_plug_5_yz = (+26.0, +136.0)
    cav_depth = 23.5  # Deep sculpted cavity floor at X = -414.5 mm

    with bd.BuildPart() as bp:
        # 1. Rear accessory housing base block (X = -438 to -422 mm, 16 mm)
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear)):
            _rear_flange_silhouette_sketch(inset=0.0)
        bd.extrude(amount=16.0)

        # 2. Integrated 4 Corner Dynafocal Mount Ear Pockets (Fig 2 item 10)
        #    Merged solidly into the perimeter flange via smooth hull necks (NO floating donuts!)
        for _, my, mz in I.DYNAFOCAL_MOUNT_POINTS:
            sy = 1.0 if my > 0 else -1.0
            with bd.BuildSketch(bd.Plane.YZ.offset(x_rear)):
                with bd.Locations((my, mz)):
                    bd.Circle(radius=23.5)
                with bd.Locations((sy * 92.0, mz * 0.88)):
                    bd.Circle(radius=21.0)
                bd.make_hull()
            bd.extrude(amount=20.0)

            # Swept forward cast gusset rib into barrel flank (clears Cyl #4 aft studs cleanly!)
            with bd.BuildPart() as gus_bp:
                with bd.BuildSketch(bd.Plane.YZ.offset(x_rear + 19.0)):
                    with bd.Locations((sy * 96.0, mz)):
                        bd.Circle(radius=14.0)
                with bd.BuildSketch(bd.Plane.YZ.offset(x_rear + 52.0)):
                    with bd.Locations((sy * 84.0, mz)):
                        bd.Circle(radius=8.5)
                bd.loft()
            bd.add(gus_bp.part)

        # 3. Smooth 3-station lateral transition from rear flange (-422) into barrel (-415)
        with bd.BuildPart() as trans_bp:
            with bd.BuildSketch(bd.Plane.YZ.offset(x_rear + 16.0)):
                _rear_flange_silhouette_sketch(inset=0.0)
            with bd.BuildSketch(bd.Plane.YZ.offset(x_rear + 19.5)):
                _arched_dome_sketch(half_y=104.0, z_arch=60.0, z_bot=I.SUMP_FLANGE_Z, r_chine=14.0)
            with bd.BuildSketch(bd.Plane.YZ.offset(x_rear + 23.0)):
                _arched_dome_sketch(half_y=98.0, z_arch=54.0, z_bot=I.SUMP_FLANGE_Z, r_chine=14.0)
            bd.loft()
        bd.add(trans_bp.part)

        # 4. Graceful upper dorsal arch transition blending Z=+184 cam crown down to Z=+152 barrel
        with bd.BuildPart() as dorsal_bp:
            with bd.BuildSketch(bd.Plane.YZ.offset(x_rear + 16.0)):
                with bd.Locations((0.0, 148.0)):
                    bd.Circle(radius=35.0)
            with bd.BuildSketch(bd.Plane.YZ.offset(x_rear + 48.0)):
                with bd.Locations((0.0, 128.0)):
                    bd.Circle(radius=22.0)
            bd.loft()
        bd.add(dorsal_bp.part)

        # 5. Integrated scalloped perimeter accessory-case bolt-ear bosses around rim
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear)):
            for by, bz in bolt_boss_yz:
                with bd.Locations((by, bz)):
                    bd.Circle(radius=8.5)
            for dy, dz in dowel_yz:
                with bd.Locations((dy, dz)):
                    bd.Circle(radius=7.5)
        bd.extrude(amount=17.0)

        # 6. DEEP SCULPTED OPEN REAR ACCESSORY CAVITY (X = -438.5 to -414.5 mm, 23.5 mm deep!)
        #    Leaves a crisp 15.5 mm wide contoured perimeter accessory mating flange rim!
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear - 0.5)):
            _rear_flange_silhouette_sketch(inset=15.5)
        bd.extrude(amount=cav_depth + 0.5, mode=bd.Mode.SUBTRACT)

        # 6b. OPEN LOWER REAR ARCH RIGHT THROUGH THE REAR FLANGE BOTTOM RIM (NO CROSS-BAR!)
        #     Cuts cleanly from Z = -114 up to Z = -58 across |Y| <= 63 mm (X = -442..-414),
        #     clearing lower idler bolt ears (inner edge |Y| = 66.04 mm) with 3 mm solid wall!
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear - 4.0)):
            with bd.Locations((0.0, -86.0)):
                bd.RectangleRounded(126.0, 56.0, radius=18.0)
        bd.extrude(amount=30.0, mode=bd.Mode.SUBTRACT)

        # 7. RADIAL CAST STIFFENING WEBS inside deep rear cavity (recessed 6.5 mm behind X = -438)
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear + 6.5)):
            # Central vertical spine web: lower arch -> main bearing -> cam boss -> top flange
            _rib_capsule((0.0, -56.0), (0.0, +172.0), radius=5.2)
            for sy in (-1.0, +1.0):
                # Upper diagonal webs: cam boss -> twin oil plug bosses (13) -> upper corner ears
                _rib_capsule((0.0, S.camshaft_z), (sy * 60.0, +116.0), radius=4.8)
                _rib_capsule((sy * 60.0, +116.0), (sy * 102.0, +110.0), radius=4.8)
                # Mid-upper diagonal webs: main bearing -> upper flanks
                _rib_capsule((sy * 28.0, +28.0), (sy * 96.0, +72.0), radius=4.6)
                # Mid-horizontal webs: main bearing -> upper idler bolt pad -> side flange
                _rib_capsule((sy * 38.0, +8.0), (sy * 76.0, +17.3), radius=4.8)
                _rib_capsule((sy * 76.0, +17.3), (sy * 98.0, +20.0), radius=4.5)
                # Lower diagonal webs: main bearing -> idler center -> lower corner mount ear
                _rib_capsule((sy * 36.0, -18.0), (sy * 67.0, -32.7), radius=5.0)
                _rib_capsule((sy * 67.0, -32.7), (sy * 102.0, -68.0), radius=5.0)
                # Lower arch cheek buttress connecting lower idler pad down to lower rim
                _rib_capsule((sy * 76.0, -82.7), (sy * 98.0, -82.7), radius=4.8)
        bd.extrude(amount=cav_depth - 4.5)

        # 8. PROUD CAST INTERNAL BOSSES rising from cavity floor (X = -414.5) back to X = -438.0
        # 8a. Stepped cast base collars around Main Bearing & Camshaft Bosses (organic cast draft feel)
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear + 12.0)):
            bd.Circle(radius=52.5)
            with bd.Locations((0.0, S.camshaft_z)):
                bd.Circle(radius=29.0)
        bd.extrude(amount=14.0)

        # 8b. Central Rear Main Bearing Boss flush at X = -438.0 mm
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear)):
            bd.Circle(radius=46.5)
        bd.extrude(amount=cav_depth + 2.0)

        # 8c. Upper Camshaft Tunnel Boss (X = -436.5 to -413.0 mm) + Oil Gallery Plug Boss (Item 5)
        #     + Twin Upper Oil Pipe-Plug Bosses (Items 13)
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear + 1.5)):
            with bd.Locations((0.0, S.camshaft_z)):
                bd.Circle(radius=24.5)
            with bd.Locations(oil_plug_5_yz):
                bd.RectangleRounded(19.0, 19.0, radius=4.5)
            for py, pz in oil_plug_13_yz:
                with bd.Locations((py, pz)):
                    bd.Circle(radius=12.0)
        bd.extrude(amount=cav_depth + 1.0)

        # 8d. Raised Machined Kidney-Shaped Idler-Shaft Mounting Pads flush at X = -438.0 mm
        for iy, iz in I.IDLER_GEAR_CENTERS_YZ:
            side = 1.0 if iy > 0 else -1.0
            ear_y = iy + side * _IDLER_FLANGE_EAR_DY
            ear_z_hi = iz + _IDLER_FLANGE_EAR_DZ
            ear_z_lo = iz - _IDLER_FLANGE_EAR_DZ
            # Upper lobe (idler center -> upper bolt ear)
            with bd.BuildSketch(bd.Plane.YZ.offset(x_rear)):
                with bd.Locations((iy, iz)):
                    bd.Circle(radius=19.0)
                with bd.Locations((ear_y, ear_z_hi)):
                    bd.Circle(radius=10.0)
                bd.make_hull()
            bd.extrude(amount=cav_depth + 2.0)
            # Lower lobe (idler center -> lower bolt ear)
            with bd.BuildSketch(bd.Plane.YZ.offset(x_rear)):
                with bd.Locations((iy, iz)):
                    bd.Circle(radius=19.0)
                with bd.Locations((ear_y, ear_z_lo)):
                    bd.Circle(radius=10.0)
                bd.make_hull()
            bd.extrude(amount=cav_depth + 2.0)

        # 9. Recessed Counterbores on Oil Plug Bosses (Items 5 & 13) and Dynafocal Mount Ears (Item 10)
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear - 1.0)):
            with bd.Locations(oil_plug_5_yz):
                bd.Rectangle(9.0, 9.0)
            for py, pz in oil_plug_13_yz:
                with bd.Locations((py, pz)):
                    bd.Circle(radius=5.5)
            for _, my, mz in I.DYNAFOCAL_MOUNT_POINTS:
                with bd.Locations((my, mz)):
                    bd.Circle(radius=16.5)
        bd.extrude(amount=7.0, mode=bd.Mode.SUBTRACT)

        # 10. Crisp Chamfered Lead-In Mouths on Rear Main Bearing & Camshaft Tunnel Bosses
        main_ch = (
            bd.Cone(
                bottom_radius=S.center_rear_main_case_bore / 2.0 + 2.6,
                top_radius=S.center_rear_main_case_bore / 2.0,
                height=2.8,
                mode=bd.Mode.PRIVATE,
            )
            .rotate(bd.Axis.Y, 90.0)
            .moved(bd.Location((x_rear + 1.2, 0.0, 0.0)))
        )
        bd.add(main_ch, mode=bd.Mode.SUBTRACT)

        cam_ch = (
            bd.Cone(
                bottom_radius=S.camshaft_journal_dia / 2.0 + 2.4,
                top_radius=S.camshaft_journal_dia / 2.0 + 0.4,
                height=2.2,
                mode=bd.Mode.PRIVATE,
            )
            .rotate(bd.Axis.Y, 90.0)
            .moved(bd.Location((x_rear + 2.5, 0.0, S.camshaft_z)))
        )
        bd.add(cam_ch, mode=bd.Mode.SUBTRACT)

        # 11. Batched Perimeter Accessory Bolt Holes & Alignment Dowel Holes (Item 9)
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear - 2.0)):
            for by, bz in bolt_boss_yz:
                with bd.Locations((by, bz)):
                    bd.Circle(radius=3.6)
            for dy, dz in dowel_yz:
                with bd.Locations((dy, dz)):
                    bd.Circle(radius=3.2)
        bd.extrude(amount=22.0, mode=bd.Mode.SUBTRACT)
    return bp.part


def _build_dynafocal_mount_lugs(x_rear: float) -> bd.Part:
    """Compatibility helper: dynafocal corner pockets are now organically integrated inside
    `_build_rear_accessory_flange_and_transition(x_rear)`."""
    return bd.Part()



def _hollow_hex_nut(
    across_flats: float,
    height: float,
    hole_dia: float,
    washer_od: float,
    washer_h: float = 1.6,
) -> bd.Part:
    """Z-aligned hollow hex nut + washer (Z in [0, washer_h + height]) clearing bolt shanks."""
    with bd.BuildPart() as bp:
        with bd.Locations((0.0, 0.0, washer_h / 2.0)):
            bd.Cylinder(radius=washer_od / 2.0, height=washer_h)
        nut = hex_head(across_flats, height, chamfer_top=height * 0.15)
        bd.add(nut.moved(bd.Location((0.0, 0.0, washer_h))))
        with bd.Locations((0.0, 0.0, (washer_h + height) / 2.0)):
            bd.Cylinder(radius=hole_dia / 2.0, height=washer_h + height + 2.0, mode=bd.Mode.SUBTRACT)
    return bp.part


def _cam_lobe(x_center: float, angle_deg: float, width: float = 11.0) -> bd.Part:
    """Build a sculpted pear-shaped cam lobe along X centered at (x_center, 0, cam_z)."""
    r_base = 17.5
    r_nose = 9.5
    lift = 10.5
    offset = lift + r_base - r_nose
    rad = math.radians(angle_deg)
    ny = offset * math.cos(rad)
    nz = S.camshaft_z + offset * math.sin(rad)
    with bd.BuildPart() as bp:
        plane = bd.Plane.YZ.offset(x_center - width / 2.0)
        with bd.BuildSketch(plane):
            with bd.Locations((0.0, S.camshaft_z)):
                bd.Circle(radius=r_base)
            with bd.Locations((ny, nz)):
                bd.Circle(radius=r_nose)
            bd.make_hull()
        bd.extrude(amount=width)
    return bp.part


def _mesh_phase_deg(y_center: float, z_center: float, teeth: int, crank_deg: float) -> float:
    """Exact tooth-in-valley angular phase (deg) for a gear meshing with crank gear at `crank_deg`."""
    alpha = math.degrees(math.atan2(z_center, y_center))
    pitch = 360.0 / teeth
    valley = (alpha + 180.0) + (I.CRANK_GEAR_TEETH / teeth) * (alpha + crank_deg)
    return (valley + 0.5 * pitch) % pitch


def _spur_gear_solid(
    x_center: float,
    y_center: float,
    z_center: float,
    pitch_dia: float,
    teeth: int,
    width: float,
    bore_radius: float,
    phase_deg: float = 0.0,
    dish_r_in: float | None = None,
    dish_r_out: float | None = None,
    dish_depth: float = 0.0,
    hub_r: float | None = None,
    hub_aft_ext: float = 0.0,
    hub_fwd_ext: float = 0.0,
) -> bd.Part:
    """Build a sculpted tapered-tooth spur gear along X with recessed web dish and stepped hub."""
    r_p = pitch_dia / 2.0
    mod = pitch_dia / teeth
    r_root = r_p - 1.15 * mod
    r_tip = r_p + 0.85 * mod
    circ_pitch = math.pi * pitch_dia / teeth
    half_root = 0.27 * circ_pitch
    half_tip = 0.14 * circ_pitch
    x0 = x_center - width / 2.0

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.YZ.offset(x0)):
            with bd.Locations((y_center, z_center)):
                bd.Circle(radius=r_root + 0.2)
                for i in range(teeth):
                    ang = math.radians(phase_deg + i * (360.0 / teeth))
                    ca, sa = math.cos(ang), math.sin(ang)
                    ty, tz = -sa, ca
                    r0 = r_root - 0.5
                    pts = [
                        (r0 * ca - half_root * ty, r0 * sa - half_root * tz),
                        (r_tip * ca - half_tip * ty, r_tip * sa - half_tip * tz),
                        (r_tip * ca + half_tip * ty, r_tip * sa + half_tip * tz),
                        (r0 * ca + half_root * ty, r0 * sa + half_root * tz),
                    ]
                    bd.Polygon(*pts)
        bd.extrude(amount=width)

        if dish_r_in and dish_r_out and dish_depth > 0.0:
            with bd.BuildSketch(bd.Plane.YZ.offset(x0 - 0.5)):
                with bd.Locations((y_center, z_center)):
                    bd.Circle(radius=dish_r_out)
                    bd.Circle(radius=dish_r_in, mode=bd.Mode.SUBTRACT)
            bd.extrude(amount=dish_depth + 0.5, mode=bd.Mode.SUBTRACT)

            with bd.BuildSketch(bd.Plane.YZ.offset(x0 + width - dish_depth)):
                with bd.Locations((y_center, z_center)):
                    bd.Circle(radius=dish_r_out)
                    bd.Circle(radius=dish_r_in, mode=bd.Mode.SUBTRACT)
            bd.extrude(amount=dish_depth + 0.5, mode=bd.Mode.SUBTRACT)

        if hub_r and (hub_aft_ext > 0.0 or hub_fwd_ext > 0.0):
            with bd.BuildSketch(bd.Plane.YZ.offset(x0 - hub_aft_ext)):
                with bd.Locations((y_center, z_center)):
                    bd.Circle(radius=hub_r)
            bd.extrude(amount=width + hub_aft_ext + hub_fwd_ext)

        if bore_radius > 0.0:
            with bd.BuildSketch(bd.Plane.YZ.offset(x0 - hub_aft_ext - 2.0)):
                with bd.Locations((y_center, z_center)):
                    bd.Circle(radius=bore_radius)
            bd.extrude(amount=width + hub_aft_ext + hub_fwd_ext + 4.0, mode=bd.Mode.SUBTRACT)
    return bp.part


@memo
def build_camshaft(crank_deg: float = 0.0) -> bd.Compound:
    """Build Lycoming 76098 camshaft + PC-O-320-B1A Fig 5 item 12 cam gear & tach drive."""
    r_j = S.camshaft_journal_dia / 2.0   # 14.2875 mm
    x_front = -80.0
    x_rear = I.X_TIMING_GEAR_CENTER - 5.5
    length = x_front - x_rear

    with bd.BuildPart() as cam_bp:
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear)):
            with bd.Locations((0.0, S.camshaft_z)):
                bd.Circle(radius=r_j - 2.1)
        bd.extrude(amount=length)

        for x0, x1 in (
            (-96.0, -80.0),
            (-262.0, -222.0),
            (-434.0, -388.0),
        ):
            with bd.BuildSketch(bd.Plane.YZ.offset(x0)):
                with bd.Locations((0.0, S.camshaft_z)):
                    bd.Circle(radius=r_j)
            bd.extrude(amount=x1 - x0)

        lobe_specs = [
            (I.X_CYL1 + I.TAPPET_BOSS_DX[0], 30.0),
            (I.X_CYL1 + I.TAPPET_BOSS_DX[1], 150.0),
            (I.X_CYL2 + I.TAPPET_BOSS_DX[1], 240.0),
            (I.X_CYL3 + I.TAPPET_BOSS_DX[0], 120.0),
            (I.X_CYL3 + I.TAPPET_BOSS_DX[1], 300.0),
            (I.X_CYL4 + I.TAPPET_BOSS_DX[1], 210.0),
        ]
        for lx, lang in lobe_specs:
            bd.add(_cam_lobe(lx, lang + 0.5 * crank_deg, width=11.0))

    cam_solid = label_shape(cam_bp.part, "camshaft_76098", Palette.MACHINED_STEEL)

    # Rear camshaft timing gear (PC-O-320-B1A Fig 5 item 12): 48 teeth, PD = 141.333 mm
    gear_w = 12.0
    x_gear_rear = I.X_TIMING_GEAR_CENTER - gear_w / 2.0
    gear_part = _spur_gear_solid(
        x_center=I.X_TIMING_GEAR_CENTER,
        y_center=0.0,
        z_center=S.camshaft_z,
        pitch_dia=I.CAM_GEAR_PD,
        teeth=I.CAM_GEAR_TEETH,
        width=gear_w,
        bore_radius=12.4,
        phase_deg=_mesh_phase_deg(0.0, S.camshaft_z, I.CAM_GEAR_TEETH, crank_deg),
        dish_r_in=27.0,
        dish_r_out=57.0,
        dish_depth=3.3,
        hub_r=27.0,
        hub_aft_ext=2.5,
        hub_fwd_ext=0.8,
    )

    with bd.BuildPart() as cam_gear_bp:
        bd.add(gear_part)
        with bd.BuildSketch(bd.Plane.YZ.offset(x_gear_rear - 5.5)):
            with bd.Locations((0.0, S.camshaft_z)):
                bd.Circle(radius=17.5)
                bd.Circle(radius=9.5, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=3.5)

        for rot_deg in (0.0, 90.0):
            with bd.BuildSketch(bd.Plane.YZ.offset(x_gear_rear - 6.0)):
                with bd.Locations((0.0, S.camshaft_z)):
                    bd.Rectangle(30.0, 4.8, rotation=rot_deg)
            bd.extrude(amount=4.8, mode=bd.Mode.SUBTRACT)

        # Machined recess ring around inner hub face (floor at X = x_gear_rear - 1.6)
        with bd.BuildSketch(bd.Plane.YZ.offset(x_gear_rear - 3.0)):
            with bd.Locations((0.0, S.camshaft_z)):
                bd.Circle(radius=24.6)
                bd.Circle(radius=17.8, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=1.4, mode=bd.Mode.SUBTRACT)

    cam_gear = label_shape(cam_gear_bp.part, "camshaft_timing_gear_12", Palette.FORGED_STEEL)

    # Tachometer drive shaft stub seated cleanly inside the cam gear hub (Fig 5 item 6)
    with bd.BuildPart() as tach_bp:
        with bd.BuildSketch(bd.Plane.YZ.offset(x_gear_rear - 13.0)):
            with bd.Locations((0.0, S.camshaft_z)):
                bd.Circle(radius=7.8)
        bd.extrude(amount=12.0)
        with bd.BuildSketch(bd.Plane.YZ.offset(x_gear_rear - 5.2)):
            with bd.Locations((0.0, S.camshaft_z)):
                bd.Rectangle(24.0, 4.0)
        bd.extrude(amount=3.2)
        with bd.BuildSketch(bd.Plane.YZ.offset(x_gear_rear - 14.0)):
            with bd.Locations((0.0, S.camshaft_z)):
                bd.Rectangle(4.2, 4.2)
        bd.extrude(amount=6.0, mode=bd.Mode.SUBTRACT)
    tach_stub = label_shape(tach_bp.part, "tachometer_drive_stub", Palette.MACHINED_STEEL)

    # 4 cam-gear hub retaining bolts seated cleanly inside R = 17.8..24.6 machined recess
    children: list[bd.Shape] = [cam_solid, cam_gear, tach_stub]
    for b_idx, (by, bz) in enumerate(bolt_circle_points(21.2, 4, start_deg=45.0), 1):
        b = hex_head(across_flats=5.2, height=3.8, chamfer_top=0.6)
        b = b.rotate(bd.Axis.Y, -90.0).moved(
            bd.Location((x_gear_rear - 1.72, by, S.camshaft_z + bz))
        )
        children.append(label_shape(b, f"cam_gear_hub_bolt_{b_idx}", Palette.FASTENER_CADMIUM))

    return bd.Compound(label="io320_b1a_camshaft_76098", children=children)


@memo
def build_rear_idler_gears(
    include_left: bool = True,
    include_right: bool = True,
    crank_deg: float = 0.0,
) -> bd.Compound:
    """Build dual Crankshaft Idler Gears (74996, Fig 5 items 2 & 4), flanged shafts (9),
    bronze bushings (3 & 5), and mounting bolts (10) on the rear crankcase face."""
    x_rear = I.X_CRANKCASE_REAR          # -438.0 mm
    x_gear = I.X_TIMING_GEAR_CENTER      # -449.0 mm
    gear_w = 12.0                        # X = -455.0 to -443.0
    children: list[bd.Shape] = []

    for iy, iz in I.IDLER_GEAR_CENTERS_YZ:
        side = 1.0 if iy > 0 else -1.0
        if side > 0 and not include_left:
            continue
        if side < 0 and not include_right:
            continue
        tag = "left" if side > 0 else "right"
        ear_y = iy + side * _IDLER_FLANGE_EAR_DY
        ear_z_hi = iz + _IDLER_FLANGE_EAR_DZ
        ear_z_lo = iz - _IDLER_FLANGE_EAR_DZ

        # 1. Flanged Idler Shaft (Fig 5 item 9) bolted flush against X = -438.0
        with bd.BuildPart() as shaft_bp:
            with bd.BuildSketch(bd.Plane.YZ.offset(x_rear - 4.5)):
                with bd.Locations((iy, iz)):
                    bd.Circle(radius=17.5)
                with bd.Locations((ear_y, ear_z_hi)):
                    bd.Circle(radius=8.5)
                with bd.Locations((ear_y, ear_z_lo)):
                    bd.Circle(radius=8.5)
                bd.make_hull()
            bd.extrude(amount=4.45)

            with bd.BuildSketch(bd.Plane.YZ.offset(x_rear - 5.5)):
                for ez in (ear_z_hi, ear_z_lo):
                    with bd.Locations((ear_y, ez)):
                        bd.Circle(radius=3.55)
            bd.extrude(amount=6.5, mode=bd.Mode.SUBTRACT)

            with bd.BuildSketch(bd.Plane.YZ.offset(x_rear - 21.5)):
                with bd.Locations((iy, iz)):
                    bd.Circle(radius=10.5)
            bd.extrude(amount=21.45)
        children.append(label_shape(shaft_bp.part, f"idler_shaft_9_{tag}", Palette.MACHINED_STEEL))

        # 2. Bronze Idler Gear Bushing (Fig 5 items 3 & 5)
        with bd.BuildPart() as bush_bp:
            with bd.BuildSketch(bd.Plane.YZ.offset(x_gear - gear_w / 2.0 - 0.3)):
                with bd.Locations((iy, iz)):
                    bd.Circle(radius=13.0)
                    bd.Circle(radius=10.7, mode=bd.Mode.SUBTRACT)
            bd.extrude(amount=gear_w + 0.4)
        children.append(label_shape(bush_bp.part, f"idler_bushing_{tag}", Palette.BEARING_BRONZE))

        # 3. Crankshaft Idler Gear 74996 (Fig 5 items 2 & 4, 26 teeth, PD = 76.556 mm)
        hub_aft = 2.6 if side > 0 else 1.4
        idler_gear = _spur_gear_solid(
            x_center=x_gear,
            y_center=iy,
            z_center=iz,
            pitch_dia=I.IDLER_GEAR_PD,
            teeth=I.IDLER_GEAR_TEETH,
            width=gear_w,
            bore_radius=13.18,
            phase_deg=_mesh_phase_deg(iy, iz, I.IDLER_GEAR_TEETH, crank_deg),
            dish_r_in=17.5,
            dish_r_out=29.5,
            dish_depth=2.8,
            hub_r=17.5,
            hub_aft_ext=hub_aft,
            hub_fwd_ext=0.0,
        )
        item_no = 4 if side > 0 else 2
        children.append(
            label_shape(
                idler_gear, f"crankshaft_idler_gear_74996_item{item_no}_{tag}", Palette.FORGED_STEEL
            )
        )

        # 4. Pair of Hex Bolts with Washers securing the idler shaft flange (Fig 5 item 10)
        for b_i, ez in enumerate((ear_z_hi, ear_z_lo), 1):
            bolt = hex_bolt_with_washer(
                shank_dia=6.6,
                shank_len=14.0,
                head_af=10.5,
                head_h=5.0,
                washer_od=13.4,
                washer_h=1.4,
            )
            bolt = bolt.rotate(bd.Axis.Y, -90.0).moved(bd.Location((x_rear - 4.58, ear_y, ez)))
            children.append(
                label_shape(bolt, f"idler_shaft_bolt_10_{tag}_{b_i}", Palette.FASTENER_CADMIUM)
            )

    return bd.Compound(label="rear_idler_gear_train_74996", children=children)


@memo
def build_spine_fasteners() -> bd.Compound:
    """Build hex through-bolts, washers, and hollow hex nuts clamping the spine & nose ears."""
    fasteners: list[bd.Shape] = []

    for idx, bx in enumerate(I.TOP_SPINE_BOLT_XS, 1):
        bolt = hex_bolt_with_washer(
            shank_dia=8.8,
            shank_len=50.5,
            head_af=14.2,
            head_h=6.0,
            washer_od=18.0,
            washer_h=1.6,
        )
        bolt = bolt.rotate(bd.Axis.X, -90.0).moved(bd.Location((bx, +21.1, 144.5)))
        fasteners.append(label_shape(bolt, f"top_spine_bolt_{idx}", Palette.FASTENER_CADMIUM))

        nut = _hollow_hex_nut(
            across_flats=14.2, height=6.2, hole_dia=9.1, washer_od=18.0, washer_h=1.6
        )
        nut = nut.rotate(bd.Axis.X, 90.0).moved(bd.Location((bx, -21.1, 144.5)))
        fasteners.append(label_shape(nut, f"top_spine_nut_{idx}", Palette.FASTENER_BLACK))

    for idx, (bx, bz) in enumerate(I.NOSE_SPINE_BOLT_XZS, 1):
        bolt = hex_bolt_with_washer(
            shank_dia=8.6,
            shank_len=48.0,
            head_af=13.5,
            head_h=5.6,
            washer_od=17.0,
            washer_h=1.5,
        )
        bolt = bolt.rotate(bd.Axis.X, -90.0).moved(bd.Location((bx, +20.1, bz)))
        fasteners.append(label_shape(bolt, f"nose_spine_bolt_{idx}", Palette.FASTENER_CADMIUM))

        nut = _hollow_hex_nut(
            across_flats=13.5, height=5.8, hole_dia=8.9, washer_od=17.0, washer_h=1.5
        )
        nut = nut.rotate(bd.Axis.X, 90.0).moved(bd.Location((bx, -20.1, bz)))
        fasteners.append(label_shape(nut, f"nose_spine_nut_{idx}", Palette.FASTENER_BLACK))

    return bd.Compound(label="crankcase_spine_fasteners", children=fasteners)


@memo
def _build_crankcase_monolith() -> bd.Part:
    """Build the full unsplit wide-deck organic crankcase casting before splitting along Y = 0."""
    deck_y = S.crankcase_deck_half_width       # 108.0 mm
    x_rear = I.X_CRANKCASE_REAR                # -438.0 mm
    z_sump = I.SUMP_FLANGE_Z                   # -104.0 mm
    z_top = S.crankcase_top_spine_z            # +154.0 mm
    cam_z = S.camshaft_z                       # +106.0 mm
    x_barrel_front = -88.0

    with bd.BuildPart() as cc:
        # --------------------------------------------------------------
        # 1. Smooth Circular-Arch Crankcase Barrel (X = -415 to -88 mm)
        #    Meets rear arch transition cleanly at X = -415 and nose loft at X = -88.
        #    Side walls recessed to |Y| = 98 mm so cylinder pads stand proud.
        # --------------------------------------------------------------
        bd.add(_build_organic_barrel(x_rear=x_rear + 23.0, x_front=x_barrel_front))

        # --------------------------------------------------------------
        # 2. Smooth Organic Multi-Station Lofted Nose (X = -88 to -12 mm)
        #    + Revolved Chamfered Oil-Seal Flange (X = -12 to 0 mm)
        #    + Sloped Top Nose-Seam Ridge & 2 Clamp-Bolt Ears
        #    + Authentic Front-Bottom Trapezoidal Sump Extension (Fig 2 items 6 & 7)
        # --------------------------------------------------------------
        bd.add(_build_lofted_nose(x_barrel_front=x_barrel_front))
        bd.add(_build_revolved_nose_seal_flange())
        bd.add(_build_sloped_nose_spine_ridge())
        bd.add(_build_front_bottom_extension())

        # --------------------------------------------------------------
        # 3. Top Spine Machined Split-Seam Flange + 6 Scalloped Clamp-Bolt Ears
        # --------------------------------------------------------------
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear + 16.0)):
            with bd.Locations((0.0, z_top - 4.0)):
                bd.RectangleRounded(22.0, 18.0, radius=4.0)
        bd.extrude(amount=x_barrel_front - (x_rear + 16.0))

        for bx in I.TOP_SPINE_BOLT_XS:
            for sign in (-1.0, +1.0):
                ear = (
                    bd.Cone(bottom_radius=14.5, top_radius=10.8, height=21.0, mode=bd.Mode.PRIVATE)
                    .rotate(bd.Axis.X, -90.0 * sign)
                    .moved(bd.Location((bx, sign * 10.5, 144.5)))
                )
                bd.add(ear)

        # --------------------------------------------------------------
        # 4. External Cast Stiffening Ribs on Recessed Barrel Flanks
        # --------------------------------------------------------------
        for rx in (-96.0, -242.0, -408.0):
            with bd.BuildSketch(bd.Plane.YZ.offset(rx - 6.0)):
                bd.RectangleRounded(202.0, 148.0, radius=36.0)
            bd.extrude(amount=12.0)

        # --------------------------------------------------------------
        # 5. Four Raised Wide-Deck Octagonal Cylinder Mounting Pad Islands
        # --------------------------------------------------------------
        for _, st in I.CYLINDERS.items():
            bd.add(_build_cylinder_pad_island(st.x, st.bank_sign, deck_y))

        # --------------------------------------------------------------
        # 6. Eight Tapered Cast Pushrod Shroud / Hydraulic Tappet Bosses
        # --------------------------------------------------------------
        for _, st in I.CYLINDERS.items():
            for dx in I.TAPPET_BOSS_DX:
                bd.add(_build_tappet_boss(st.x + dx, st.bank_sign, deck_y))

        # --------------------------------------------------------------
        # 7. Contoured Scalloped Bottom Oil-Sump Perimeter Flange (Z = -104 to -91 mm)
        #    ONLY along side rails (|Y| = 78..99.5) + scalloped bolt ears so the rear
        #    lower arch stays 100% WIDE OPEN with zero coplanar bottom cross-bar!
        # --------------------------------------------------------------
        sump_side_xs = [-94.0, -144.0, -194.0, -242.0, -290.0, -340.0, -390.0, -424.0]
        sump_x_min = x_rear + 14.0  # -424.0 mm (blends cleanly into rear corner cheeks)
        sump_x_max = -88.0          # Joins tapered front-bottom extension cleanly
        sump_cx = 0.5 * (sump_x_min + sump_x_max)
        sump_len = sump_x_max - sump_x_min

        with bd.BuildSketch(bd.Plane.XY.offset(z_sump)):
            for sy in (-1.0, +1.0):
                with bd.Locations((sump_cx, sy * 88.5)):
                    bd.RectangleRounded(sump_len, 22.0, radius=6.0)
            # Scalloped rounded perimeter sump bolt-hole ears protruding proudly along both rails
            for sx in sump_side_xs:
                for sy in (-98.5, +98.5):
                    with bd.Locations((sx, sy)):
                        bd.Circle(radius=9.0)
        bd.extrude(amount=13.0)

        # Vertical external cast stiffening gussets blending scalloped sump flange up into flanks
        for sx in (-118.0, -168.0, -218.0, -266.0, -315.0, -365.0, -408.0):
            for sy in (-1.0, +1.0):
                with bd.BuildSketch(bd.Plane.YZ.offset(sx - 4.0)):
                    bd.Polygon(
                        (sy * 90.0, z_sump + 11.0),
                        (sy * 103.5, z_sump + 11.0),
                        (sy * 100.0, z_sump + 24.0),
                        (sy * 92.0, z_sump + 38.0),
                        (sy * 86.0, z_sump + 38.0),
                        align=None,
                    )
                bd.extrude(amount=8.0)

        # --------------------------------------------------------------
        # 8. Deeply Sculpted Rear Accessory Flange Cavity (Z peaking ~+185 mm)
        #    + Radial Webs + Integrated 4 Corner Dynafocal Mount Pockets
        # --------------------------------------------------------------
        bd.add(_build_rear_accessory_flange_and_transition(x_rear))

        # --------------------------------------------------------------
        # 9. Right-Rear Oil Filler / Dipstick Boss (behind Cyl #3)
        # --------------------------------------------------------------
        ofx, ofy, ofz = I.OIL_FILLER_BOSS_XYZ
        with bd.Locations((ofx, ofy, ofz)):
            bd.Cone(bottom_radius=24.0, top_radius=20.0, height=40.0, rotation=(-25.0, 0.0, 0.0))

        # --------------------------------------------------------------
        # 10. Hollow Internal Crank Bays + WIDE-OPEN UNDERSIDE CAVITY
        #     + OPEN LOWER REAR ARCH + SCULPTED ARCHED CENTER MAIN BULKHEAD!
        # --------------------------------------------------------------
        # 10a. Full internal crank-throw bays (Bay 1 & Bay 2)
        for bx_rear, bx_front in ((-221.5, -96.5), (-387.5, -262.5)):
            with bd.BuildSketch(bd.Plane.YZ.offset(bx_rear)):
                bd.RectangleRounded(176.0, 178.0, radius=32.0)
            bd.extrude(amount=bx_front - bx_rear, mode=bd.Mode.SUBTRACT)

        # 10b. WIDE-OPEN Bottom Underside Cutout across Bay 1 & Bay 2 (164 mm wide, |Y| <= 82)
        with bd.BuildSketch(bd.Plane.XY.offset(z_sump - 4.0)):
            with bd.Locations((-159.0, 0.0)):
                bd.RectangleRounded(125.0, 164.0, radius=14.0)
            with bd.Locations((-325.0, 0.0)):
                bd.RectangleRounded(125.0, 164.0, radius=14.0)
        bd.extrude(amount=80.0, mode=bd.Mode.SUBTRACT)

        # 10c. OPEN LOWER REAR FACE into Oil Sump Cavity (Fig 2 bottom drawing!)
        #      Guaranteed 100% open through Z = -104 via Plane.XY upward cut + YZ arched roof!
        #      Doorway (126 mm wide, |Y| <= 63) through rear flange (-444..-418) cleanly clears
        #      lower idler bolt pads (|Y| = 76.04, R = 10 -> inner |Y| = 66.04 mm!), then widens
        #      immediately to full 164 mm sump cavity width (|Y| <= 82) from X = -420 to -386.5!
        with bd.BuildSketch(bd.Plane.XY.offset(z_sump - 6.0)):
            with bd.Locations((-431.0, 0.0)):
                bd.Rectangle(28.0, 126.0)
            with bd.Locations((-403.0, 0.0)):
                bd.Rectangle(36.0, 164.0)
        bd.extrude(amount=34.0, mode=bd.Mode.SUBTRACT)  # Cuts Z = -110 to -76 with zero bottom bar!

        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear - 4.0)):
            with bd.Locations((0.0, -84.0)):
                bd.RectangleRounded(126.0, 52.0, radius=18.0)
        bd.extrude(amount=26.0, mode=bd.Mode.SUBTRACT)

        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear + 18.0)):
            with bd.Locations((0.0, -84.0)):
                bd.RectangleRounded(164.0, 52.0, radius=18.0)
        bd.extrude(amount=34.0, mode=bd.Mode.SUBTRACT)

        # 10d. Sculpted Arched Underside Cutout under Center Main Bearing Bulkhead (-263..-221)
        #      Leaves 23.8 mm solid main bearing saddle + sleek central split-seam keel rib!
        for sy in (-1.0, +1.0):
            with bd.BuildSketch(bd.Plane.YZ.offset(-263.5)):
                with bd.Locations((sy * 44.0, -86.0)):
                    bd.RectangleRounded(68.0, 52.0, radius=16.0)
            bd.extrude(amount=43.0, mode=bd.Mode.SUBTRACT)
        with bd.BuildSketch(bd.Plane.XY.offset(z_sump - 6.0)):
            with bd.Locations((-242.0, 0.0)):
                bd.Rectangle(44.0, 164.0)
        bd.extrude(amount=42.0, mode=bd.Mode.SUBTRACT)  # Cuts Z = -110 to -68 cleanly under keel!

        # 10e. Open transition arch under Front Main Bulkhead (-97.5..-82.0) into front pocket
        with bd.BuildSketch(bd.Plane.YZ.offset(-98.0)):
            with bd.Locations((0.0, -86.0)):
                bd.RectangleRounded(124.0, 48.0, radius=16.0)
        bd.extrude(amount=18.0, mode=bd.Mode.SUBTRACT)

        # --------------------------------------------------------------
        # 11. Precision Main Bearing Bores (SSP-1776-5 Ref 500 Chart G**)
        # --------------------------------------------------------------
        with bd.BuildSketch(bd.Plane.YZ.offset(I.X_FRONT_MAIN_END - 4.0)):
            bd.Circle(radius=S.front_main_case_bore / 2.0)
        bd.extrude(amount=106.0, mode=bd.Mode.SUBTRACT)

        with bd.BuildSketch(bd.Plane.YZ.offset(-14.0)):
            bd.Circle(radius=42.0)
        bd.extrude(amount=16.0, mode=bd.Mode.SUBTRACT)

        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear - 2.0)):
            bd.Circle(radius=S.center_rear_main_case_bore / 2.0)
        bd.extrude(amount=I.X_CENTER_MAIN_START - x_rear + 8.0, mode=bd.Mode.SUBTRACT)

        # --------------------------------------------------------------
        # 12. Camshaft Tunnel Bore (Z = +106 mm) + R = 32 mm Cam Lobe Relief Pockets
        # --------------------------------------------------------------
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear - 2.0)):
            with bd.Locations((0.0, cam_z)):
                bd.Circle(radius=S.camshaft_journal_dia / 2.0 + 0.5)
        bd.extrude(amount=-78.0 - (x_rear - 2.0), mode=bd.Mode.SUBTRACT)

        for cam_x0, cam_x1 in ((-221.0, -97.0), (-387.0, -263.0)):
            with bd.BuildSketch(bd.Plane.YZ.offset(cam_x0)):
                with bd.Locations((0.0, cam_z)):
                    bd.Circle(radius=32.0)
            bd.extrude(amount=cam_x1 - cam_x0, mode=bd.Mode.SUBTRACT)

        # --------------------------------------------------------------
        # 13. Batched Per-Bank Cylinder Spigot Bores, Tapped Stud Holes,
        #     Exact SSP-1776-5 Ref 511 Tappet Bores (R = 9.135 mm) +
        #     Inner Ø35 mm Mushroom Tappet Foot Relief Pockets + Outer Seal Counterbores
        # --------------------------------------------------------------
        tappet_bore_r = S.tappet_bore_id / 2.0          # 9.135 mm (SSP-1776-5 Ref 511)
        tappet_foot_pocket_r = S.tappet_foot_dia / 2.0 + 2.0  # 17.5 mm (clears Ø31 mm mushroom feet!)

        for bank_sign in (-1, +1):
            bank_cyls = [st for st in I.CYLINDERS.values() if st.bank_sign == bank_sign]

            # Spigot bores (Ø140 mm) batched per bank
            y_cut_start = bank_sign * (deck_y + 12.0)
            y_cut_end = bank_sign * 72.0
            y_lo = min(y_cut_start, y_cut_end)
            with bd.BuildSketch(bd.Plane.XZ.offset(-y_lo)):
                for st in bank_cyls:
                    with bd.Locations((st.x, 0.0)):
                        bd.Circle(radius=S.crankcase_cyl_spigot_bore / 2.0)
            bd.extrude(amount=-abs(y_cut_start - y_cut_end), mode=bd.Mode.SUBTRACT)

            # Analytical conical spigot mouth chamfers (2.2 mm lead-in at |Y| = 108 mm)
            for st in bank_cyls:
                ch = (
                    bd.Cone(
                        bottom_radius=S.crankcase_cyl_spigot_bore / 2.0,
                        top_radius=S.crankcase_cyl_spigot_bore / 2.0 + 2.4,
                        height=2.6,
                        mode=bd.Mode.PRIVATE,
                    )
                    .rotate(bd.Axis.X, -90.0 * bank_sign)
                    .moved(bd.Location((st.x, bank_sign * (deck_y - 0.8), 0.0)))
                )
                bd.add(ch, mode=bd.Mode.SUBTRACT)

            # All 16 tapped stud pilot holes per bank batched into 1 subtract
            ys = bank_sign * (deck_y - 6.0)
            ye = bank_sign * (deck_y + 2.0)
            with bd.BuildSketch(bd.Plane.XZ.offset(-min(ys, ye))):
                for st in bank_cyls:
                    for dx, dz, dia in I.WIDE_DECK_STUD_PATTERN:
                        with bd.Locations((st.x + dx, dz)):
                            bd.Circle(radius=dia / 2.0 + 0.18)
            bd.extrude(amount=-abs(ye - ys), mode=bd.Mode.SUBTRACT)

            # All 4 precision tappet bores per bank (exact S.tappet_bore_id = 18.270 mm)
            y_in = bank_sign * 14.0
            y_out = bank_sign * (deck_y + 14.0)
            with bd.BuildSketch(bd.Plane.XZ.offset(-min(y_in, y_out))):
                for st in bank_cyls:
                    for dx in I.TAPPET_BOSS_DX:
                        with bd.Locations((st.x + dx, I.TAPPET_BOSS_Z_END)):
                            bd.Circle(radius=tappet_bore_r)
            bd.extrude(amount=-abs(y_out - y_in), mode=bd.Mode.SUBTRACT)

            # Inner Ø35 mm mushroom tappet foot clearance pockets (|Y| = 15.8 -> 44.0 mm)
            # Opens every tappet bore cleanly into the cam lobe bay so Ø31 mm mushroom feet clear
            # all camshaft bulkheads with zero overlap while preserving cam journal walls (R=14.8)!
            y_fp0 = bank_sign * 15.8
            y_fp1 = bank_sign * 44.0
            with bd.BuildSketch(bd.Plane.XZ.offset(-min(y_fp0, y_fp1))):
                for st in bank_cyls:
                    for dx in I.TAPPET_BOSS_DX:
                        with bd.Locations((st.x + dx, I.TAPPET_BOSS_Z_END)):
                            bd.Circle(radius=tappet_foot_pocket_r)
            bd.extrude(amount=-abs(y_fp1 - y_fp0), mode=bd.Mode.SUBTRACT)

            # All 4 outer pushrod-tube rubber-seal counterbores per bank batched into 1 subtract
            ys_c = bank_sign * (deck_y + 3.0)
            ye_c = bank_sign * (deck_y + 12.0)
            with bd.BuildSketch(bd.Plane.XZ.offset(-min(ys_c, ye_c))):
                for st in bank_cyls:
                    for dx in I.TAPPET_BOSS_DX:
                        with bd.Locations((st.x + dx, I.TAPPET_BOSS_Z_END)):
                            bd.Circle(radius=12.0)
            bd.extrude(amount=-abs(ye_c - ys_c), mode=bd.Mode.SUBTRACT)

        # --------------------------------------------------------------
        # 14. Batched Perimeter Bolt Holes & Scalloped Spine Spot-Faces:
        #     Top Spine, Nose Spine, Scalloped Sump Flange, Front-Bottom Studs,
        #     Dynafocal Lugs, Idler Mounts, Oil Filler Bore
        # --------------------------------------------------------------
        with bd.BuildSketch(bd.Plane.XZ.offset(24.0)):
            for bx in I.TOP_SPINE_BOLT_XS:
                with bd.Locations((bx, 144.5)):
                    bd.Circle(radius=4.7)
            for bx, bz in I.NOSE_SPINE_BOLT_XZS:
                with bd.Locations((bx, bz)):
                    bd.Circle(radius=4.6)
        bd.extrude(amount=-48.0, mode=bd.Mode.SUBTRACT)

        # Authentic Lycoming machined spot-face pockets recessed into arched dome & nose slope
        for sign in (-1.0, +1.0):
            y_start = sign * 21.0
            y_end = sign * 65.0
            with bd.BuildSketch(bd.Plane.XZ.offset(-min(y_start, y_end))):
                for bx in I.TOP_SPINE_BOLT_XS:
                    with bd.Locations((bx, 144.5)):
                        bd.Circle(radius=11.0)
            bd.extrude(amount=-abs(y_end - y_start), mode=bd.Mode.SUBTRACT)

            y_ns = sign * 20.0
            y_ne = sign * 60.0
            with bd.BuildSketch(bd.Plane.XZ.offset(-min(y_ns, y_ne))):
                for bx, bz in I.NOSE_SPINE_BOLT_XZS:
                    with bd.Locations((bx, bz)):
                        bd.Circle(radius=10.5)
            bd.extrude(amount=-abs(y_ne - y_ns), mode=bd.Mode.SUBTRACT)

        # Scalloped oil-sump side-rail perimeter bolt holes + front-bottom flange holes & stud pilots
        with bd.BuildSketch(bd.Plane.XY.offset(z_sump - 2.0)):
            for sx in sump_side_xs:
                for sy in (-98.5, +98.5):
                    with bd.Locations((sx, sy)):
                        bd.Circle(radius=3.6)
            # Front-bottom flange bolt holes (non-stud positions)
            for fx, fy in ((-66.0, -46.0), (-42.0, -34.0), (-30.0, +24.0)):
                with bd.Locations((fx, fy)):
                    bd.Circle(radius=3.8)
            # Tapped pilot holes for the 3 front-bottom studs (Fig 2 items 6 & 7)
            for fx, fy, dia in _FRONT_BOTTOM_STUD_SPECS:
                with bd.Locations((fx, fy)):
                    bd.Circle(radius=dia / 2.0 + 0.25)
        bd.extrude(amount=18.0, mode=bd.Mode.SUBTRACT)

        # Dynafocal rear mount thru-bores
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear - 2.0)):
            for _, my, mz in I.DYNAFOCAL_MOUNT_POINTS:
                with bd.Locations((my, mz)):
                    bd.Circle(radius=10.5)
        bd.extrude(amount=46.0, mode=bd.Mode.SUBTRACT)

        # Rear idler-shaft mounting tapped holes
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear - 2.0)):
            for iy, iz in I.IDLER_GEAR_CENTERS_YZ:
                side = 1.0 if iy > 0 else -1.0
                ear_y = iy + side * _IDLER_FLANGE_EAR_DY
                for ez in (iz + _IDLER_FLANGE_EAR_DZ, iz - _IDLER_FLANGE_EAR_DZ):
                    with bd.Locations((ear_y, ez)):
                        bd.Circle(radius=3.55)
        bd.extrude(amount=18.0, mode=bd.Mode.SUBTRACT)

        # Right-rear oil filler / dipstick bore
        with bd.Locations((ofx, ofy, ofz)):
            bd.Cylinder(radius=13.5, height=52.0, rotation=(-25.0, 0.0, 0.0), mode=bd.Mode.SUBTRACT)

    return cc.part



@memo
def build_crankcase_halves() -> tuple[bd.Part, bd.Part]:
    """Split the crankcase monolith cleanly on Y = 0 into (left_half_+Y, right_half_-Y)."""
    monolith = _build_crankcase_monolith()
    big_left = bd.Box(800, 400, 600, align=(bd.Align.CENTER, bd.Align.MIN, bd.Align.CENTER)).moved(
        bd.Location((-220, 0, 0))
    )
    big_right = bd.Box(800, 400, 600, align=(bd.Align.CENTER, bd.Align.MAX, bd.Align.CENTER)).moved(
        bd.Location((-220, 0, 0))
    )
    left_half = label_shape(monolith & big_left, "crankcase_left_half_LW13810", Palette.LYCOMING_GRAY)
    right_half = label_shape(monolith & big_right, "crankcase_right_half_LW13810", Palette.LYCOMING_GRAY)
    return left_half, right_half


@memo
def build_cylinder_deck_studs(include_right: bool = True, include_left: bool = True) -> bd.Compound:
    """Build the 32 cylinder hold-down studs (8 per cylinder deck) seated in deck pilot bores."""
    studs: list[bd.Shape] = []
    deck_y = S.crankcase_deck_half_width
    for cyl_no, st in I.CYLINDERS.items():
        if st.bank_sign < 0 and not include_right:
            continue
        if st.bank_sign > 0 and not include_left:
            continue
        for s_idx, (dx, dz, dia) in enumerate(I.WIDE_DECK_STUD_PATTERN, 1):
            protrusion = 34.0 if dia > 11.0 else 28.0
            embed = 5.5
            s = threaded_stud(dia, protrusion + embed, chamfer_tip=0.8)
            rot_x = -90.0 if st.bank_sign > 0 else 90.0
            s = s.rotate(bd.Axis.X, rot_x).moved(
                bd.Location((st.x + dx, st.bank_sign * (deck_y - embed), dz))
            )
            studs.append(label_shape(s, f"cyl{cyl_no}_deck_stud_{s_idx}", Palette.FASTENER_BLACK))
    return bd.Compound(label="crankcase_deck_studs", children=studs)


@memo
def build_main_bearing_shells() -> bd.Compound:
    """Build the 3 tri-metal main bearing shell pairs seated in the crankcase bulkheads."""
    r_j = S.main_journal_dia / 2.0
    r_front_od = S.front_main_case_bore / 2.0
    r_rear_od = S.center_rear_main_case_bore / 2.0
    groove = S.front_main_annular_groove

    shells: list[bd.Shape] = []
    front_len = I.X_FRONT_MAIN_START - I.X_FRONT_MAIN_END
    land = (front_len - groove) / 2.0
    fillet_clr = 3.2  # Authentic axial clearance for crankshaft R2.8 mm journal root fillets
    for tag, x0, length, r_od in (
        ("main_bearing_front_fwd", I.X_FRONT_MAIN_START - land, land, r_front_od),
        ("main_bearing_front_aft", I.X_FRONT_MAIN_END + fillet_clr, land - fillet_clr, r_front_od),
        (
            "main_bearing_center",
            I.X_CENTER_MAIN_END + fillet_clr,
            (I.X_CENTER_MAIN_START - I.X_CENTER_MAIN_END) - 2.0 * fillet_clr,
            r_rear_od,
        ),
        (
            "main_bearing_rear",
            I.X_REAR_MAIN_END + 0.5,
            (I.X_REAR_MAIN_START - I.X_REAR_MAIN_END) - fillet_clr - 0.5,
            r_rear_od,
        ),
    ):
        with bd.BuildPart() as bp:
            with bd.BuildSketch(bd.Plane.YZ.offset(x0)):
                bd.Circle(radius=r_od - 0.08)
                bd.Circle(radius=r_j + 0.05, mode=bd.Mode.SUBTRACT)
            bd.extrude(amount=length)
        shells.append(label_shape(bp.part, tag, Palette.BEARING_SHELL))
    return bd.Compound(label="crankcase_main_bearing_shells", children=shells)


@memo
def build_front_bottom_studs(include_right: bool = True, include_left: bool = True) -> bd.Compound:
    """Build the 3 downward-projecting black front-bottom alignment/sump studs (Fig 2 items 6 & 7)."""
    studs: list[bd.Shape] = []
    z_sump = I.SUMP_FLANGE_Z
    embed = 6.0
    for name, sx, sy, dia, protrusion in _FRONT_BOTTOM_STUD_FULL_SPECS:
        if sy > 0 and not include_left:
            continue
        if sy < 0 and not include_right:
            continue
        s = threaded_stud(dia, protrusion + embed, chamfer_tip=0.7)
        s = s.rotate(bd.Axis.X, 180.0).moved(bd.Location((sx, sy, z_sump + embed)))
        studs.append(label_shape(s, name, Palette.FASTENER_BLACK))
    return bd.Compound(label="crankcase_front_bottom_studs", children=studs)


def _get_cam_builders():
    """Resolve Wave 1.5B camshaft.py builders if present, else fall back cleanly."""
    if _ext_camshaft is not None:
        return _ext_camshaft.build_camshaft, _ext_camshaft.build_rear_idler_gears
    return build_camshaft, build_rear_idler_gears


def build_crankcase(
    include_left: bool = True,
    include_right: bool = True,
    include_camshaft: bool = True,
    crank_deg: float = 0.0,
) -> bd.Compound:
    """Assemble the IO-320-B1A crankcase halves, main bearings, deck studs, front-bottom studs,
    spine bolts, and (optionally) the camshaft & rear crankshaft idler gear train."""
    left_half, right_half = build_crankcase_halves()
    children: list[bd.Shape] = []
    if include_left:
        children.append(left_half)
    if include_right:
        children.append(right_half)
    children.append(build_cylinder_deck_studs(include_right=include_right, include_left=include_left))
    children.append(build_front_bottom_studs(include_right=include_right, include_left=include_left))
    if include_left and include_right:
        children.append(build_main_bearing_shells())
        children.append(build_spine_fasteners())
    if include_camshaft:
        cam_fn, idler_fn = _get_cam_builders()
        children.append(cam_fn(crank_deg=crank_deg))
        children.append(
            idler_fn(
                include_left=include_left,
                include_right=include_right,
                crank_deg=crank_deg,
            )
        )
    return bd.Compound(label="io320_b1a_crankcase_LW13810", children=children)


@model
def crankcase():
    """Bare Lycoming IO-320-B1A Wide-Deck Crankcase Assembly matching PC-O-320-B1A Fig 2."""
    return build_crankcase(include_left=True, include_right=True, include_camshaft=False)


@model
def crankcase_open_left():
    """Open Left Crankcase Half (+Y) exposing main bearing saddles & split mating face."""
    return build_crankcase(include_left=True, include_right=False, include_camshaft=False)


if __name__ == "__main__":
    crankcase()
    crankcase_open_left()

