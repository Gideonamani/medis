"""Dynamic counterweight LW-19227, or the older LW-19225, on its rollers, and the ears of the crankshaft web that carry two of them.

Each weight hangs on two rollers, loose in bushed holes that are larger than the rollers. Turning throws it outward; a change
of speed lets it swing a little along the crankshaft's rim, and it swings back in step with the vibration it is there to absorb.
How fast it swings, in cycles per turn, is its order: `order**2 = PIVOT / swing(roller)`. Two published rollers in one published
bore give the same `PIVOT` to 1 %, which places the holes on the crankshaft.

Drawn with the web's length along Y and its middle at X 0; the ears and weights stand toward +Z and -Z. Sources are in dossier 08
of the O-540-A4E5.
"""

from __future__ import annotations

from math import hypot

import build123d as bd

from core import castings as C
from core.materials import Palette
from core.part_motion import with_motion
from core.part_roles import with_role
from core.shape_ops import single_solid, styled

INCH = 25.4
BORE = 0.7495 * INCH            # documented: SI 1143C, 0.7485-0.7505 in, ground bushings; the ear's bushings alike
BUSHING_OD = 0.93925 * INCH     # documented: SI 1143C Table 2, 71903-A
HOLES_APART = 2.125 * INCH      # documented: SI 1143C Fig. A-2, one of its two; photograph 11 tells which (2.79 bores, against 2.84 and 2.40)
HOLES_TO_FLAT = 0.740 * INCH    # documented: SI 1012L Table A-2, LW-19227D
LEAST_WEIGHT_KG = 1.846 * 0.45359237  # documented: the same table
ROLLER_D = {"72797": 0.69125 * INCH, "72965": 0.65995 * INCH}  # documented: SI 1535
ORDER = {"72797": 6.3, "72965": 5.1}                            # documented: PC-515-A4E5 Fig. 5
SAME_ORDER = {"70416": "72797", "72022": "72965"}               # documented: PC-115-1 Fig. 4 gives the older pair the same two orders, so the same swing
STEEL_KG_MM3 = 7.85e-6


def swing(roller: str) -> float:
    """Radius of the path the weight swings on: what the roller is smaller than its two bores."""
    return BORE - ROLLER_D[roller]


PIVOT = sum(ORDER[r] ** 2 * swing(r) for r in ORDER) / len(ORDER)  # derived: crank axis to the middle of that path
CG_PAST_HOLES = 4.0             # reconstructed: SI 1012L Fig. A-1; the drilled hole marks the centre of gravity (SI 1143C)
EAR_HOLES_Z = PIVOT - CG_PAST_HOLES
WEIGHT_HOLES_Z = EAR_HOLES_Z + sum(map(swing, ORDER)) / len(ORDER)  # where the weight is drawn, between its two rollers' heights

# --- the ear and its web, photograph 11 at the scale of the ear's own bores ---
EAR_T, EAR_LOBE_R, EAR_WAIST = 10.0, 20.0, 4.5
WEB_FLAT_Z = 31.0               # the web is machined flat here beside the ears, so that a weight at rest does not touch it

# --- the weight: outline from SI 1012L Fig. A-1, slot from the 0.440 in spacer that fits it, windows from photograph 09 ---
RIM_R = 89.7                    # derived: gives the published least weight (`mass_and_middle`); Fig. A-1 scales to 87. About the crank axis
SLOT = 0.440 * INCH
SLOT_R, SLOT_HALF_Y = 77.0, 64.0
WINDOW_Y = (11.0, 62.0)
FACE_T, RIM_T = 31.0, 32.0      # derived: the rods pass 16.8 mm from the middle; photograph 09 shows about 32 at mid rim
CG_HOLE_D = 0.375 * INCH
WASHER_T, RING_T = 1.5, 1.2
RING_X = FACE_T / 2 - 2.2    # the ring's inner face
BUSHING_X = RING_X - WASHER_T - 0.05


def _yz(*shapes, x: float, thick: float) -> bd.Solid:
    return bd.extrude(C.yz_plane(x - thick / 2) * sum(shapes[1:], shapes[0]), amount=thick)


def _ring(od: float, bore: float, x0: float, x1: float, y: float, z: float) -> bd.Solid:
    return C.cyl_x(x0, x1, od, y, z).cut(C.cyl_x(x0 - 1.0, x1 + 1.0, bore, y, z))


def _holes(z: float) -> tuple[tuple[float, float], ...]:
    return tuple((s * HOLES_APART / 2, z) for s in (1, -1))


def web_with_ears(web: bd.Shape) -> bd.Shape:
    """The long web between two crankpins, drawn about X 0, with its flats and an ear each side."""
    span = 400.0
    web = C.cut_all(web, [bd.Box(span, span, 60.0).moved(bd.Location((0.0, 0.0, s * (WEB_FLAT_Z + 30.0)))) for s in (1, -1)])
    y, top = HOLES_APART / 2, EAR_HOLES_Z + EAR_LOBE_R
    # ears from inside the web, so that they join it over their whole foot
    foot = 15.0
    face = (bd.Pos(0, (foot + EAR_HOLES_Z) / 2) * bd.Rectangle(2 * (y + EAR_LOBE_R), EAR_HOLES_Z - foot)
            + bd.Pos(0, (foot + top - EAR_WAIST) / 2) * bd.Rectangle(2 * y, top - EAR_WAIST - foot)
            + bd.Pos(0, (foot + WEB_FLAT_Z) / 2) * bd.Rectangle(2 * (y + EAR_LOBE_R + 10.0), WEB_FLAT_Z - foot)
            + [bd.Pos(at, EAR_HOLES_Z) * bd.Circle(EAR_LOBE_R) for at in (y, -y)])
    corners = [v for v in face.vertices() if abs(abs(v.X) - (y + EAR_LOBE_R)) < 0.01 and abs(v.Y - WEB_FLAT_Z) < 0.01]
    waist = [v for v in face.vertices() if abs(v.Y - (top - EAR_WAIST)) < 0.01]
    if (len(corners), len(waist)) != (2, 2):
        raise ValueError(f"the ear's outline has {len(corners)} corners at its foot and {len(waist)} at its waist, not 2 and 2")
    face = bd.fillet([*corners, *waist], 8.0)
    ear = _yz(face, x=0.0, thick=EAR_T)
    ear = C.cut_all(ear, [C.cyl_x(-EAR_T, EAR_T, BUSHING_OD, *at) for at in _holes(EAR_HOLES_Z)])
    return C.fuse_all([web, ear, ear.rotate(bd.Axis.X, 180.0)])


def counterweight() -> bd.Solid:
    """LW-19227 with its holes at `WEIGHT_HOLES_Z`, toward +Z."""
    z = WEIGHT_HOLES_Z
    flat, far = z - HOLES_TO_FLAT, 2 * RIM_R
    half = RIM_T / 2
    disc = C.cyl_x(-half, half, 2 * RIM_R)
    body = disc & bd.Box(far, far, far).moved(bd.Location((0, 0, flat + far / 2)))
    cuts = [C.cyl_x(-half - 1, half + 1, BUSHING_OD, *at) for at in _holes(z)]
    cuts.append(C.cyl_x(-half - 1, half + 1, CG_HOLE_D, 0, z + CG_PAST_HOLES))
    # the flat stands proud in its middle, over the holes
    cuts += [bd.Box(far, 60.0, 8.0).moved(bd.Location((0, s * (31.0 + 30.0), flat))) for s in (1, -1)]
    slot = bd.Box(SLOT, 2 * SLOT_HALF_Y, far).moved(bd.Location((0, 0, 0)))
    cuts.append(slot & C.cyl_x(-half, half, 2 * SLOT_R))
    for s in (1, -1):
        cuts.append(bd.Box(SLOT, WINDOW_Y[1] - WINDOW_Y[0], 80.0).moved(bd.Location((0, s * sum(WINDOW_Y) / 2, z + 40.0))))
        # the face is lower round the holes, and the rim stands a little proud of it
        edge = [(-90.0, 13.0), (-27.0, 13.0), (-7.0, 6.5), (7.0, 6.5), (27.0, 13.0), (90.0, 13.0), (90.0, -80.0), (-90.0, -80.0)]
        lower = bd.make_face(bd.Polyline(*edge, close=True).edges())
        lower = bd.fillet([v for v in lower.vertices() if abs(v.X) < 30.0], 5.0)
        cuts.append(_yz(bd.Pos(0, z) * lower, x=s * (FACE_T / 2 + 4.0), thick=8.0))
        cuts += [_ring(BUSHING_OD + 1.6, BUSHING_OD - 0.4, s * RING_X, s * (RING_X + RING_T), *at) if s > 0 else
                 _ring(BUSHING_OD + 1.6, BUSHING_OD - 0.4, -RING_X - RING_T, -RING_X, *at) for at in _holes(z)]
    body = single_solid(C.cut_all(body, cuts))
    outer = [e for e in body.edges() if e.geom_type == bd.GeomType.CIRCLE and abs(e.radius - RIM_R) < 0.05 and abs(abs(e.center().X) - half) < 2.0]
    return single_solid(C.safe_chamfer(body, outer, 1.2)[0])


def mass_and_middle(weight: bd.Shape) -> tuple[float, float]:
    """The counterweight's mass in kg with its bushings, and how far past its holes its centre of gravity is."""
    z = WEIGHT_HOLES_Z
    ring = 3.141593 / 4 * (BUSHING_OD ** 2 - BORE ** 2) * (BUSHING_X - SLOT / 2) * 4
    middle = weight.center(bd.CenterOf.MASS).Z
    return (weight.volume + ring) * STEEL_KG_MM3, weight.volume * (middle - z) / (weight.volume + ring)


def _washer(x0: float, x1: float, y: float, z: float) -> bd.Solid:
    holes = [C.cyl_x(x0 - 1, x1 + 1, 3.0, y + 4.6 * dy, z + 4.6 * dz) for dy, dz in ((0.0, 1.0), (0.866, -0.5), (-0.866, -0.5))]
    return C.cut_all(C.cyl_x(x0, x1, BUSHING_OD - 0.3, y, z), holes)


def _snap_ring(x0: float, x1: float, y: float, z: float) -> bd.Solid:
    """LW-14820: a round ring, open 9 mm, with an eye at each end."""
    r = BUSHING_OD / 2 + 0.7
    ring = _ring(2 * r, 2 * r - 4.0, x0, x1, y, z)
    gap = bd.Box(5.0, 9.0, 12.0).moved(bd.Location(((x0 + x1) / 2, y, z + r)))
    eyes = [_ring(4.0, 1.6, x0, x1, y + s * 6.0, z + r - 4.2) for s in (1, -1)]
    return single_solid(C.fuse_all([ring.cut(gap), *eyes]))


def hung_weight(place: int, roller: str, weight: str = "LW-19227", ear_bushing: str = "73810", bushing: str = "71903-A") -> list[bd.Shape]:
    """One counterweight at place 1 (+Z) or 2 (-Z) of SI 1012L Fig. 2, with what holds it, thrown out as when running."""
    number, roller = roller, SAME_ORDER.get(roller, roller)
    grey, dark = Palette.FORGED_STEEL, Palette.MACHINED_STEEL
    out = [styled(counterweight().moved(bd.Location((0, 0, EAR_HOLES_Z + swing(roller) - WEIGHT_HOLES_Z))), f"{weight}_Counterweight_{place}", grey)]
    weight_z, roller_z = EAR_HOLES_Z + swing(roller), EAR_HOLES_Z + swing(roller) / 2
    for n, (y, _) in enumerate(_holes(0.0), 1):
        at = f"{place}{'AB'[n - 1]}"
        out += [styled(_ring(BUSHING_OD, BORE, -EAR_T / 2, EAR_T / 2, y, EAR_HOLES_Z), f"{ear_bushing}_Crankshaft_Ear_Bushing_{at}", dark),
                styled(_ring(ROLLER_D[roller], 9.5, -RING_X + WASHER_T + 0.1, RING_X - WASHER_T - 0.1, y, roller_z), f"{number}_Counterweight_Roller_{at}", dark)]
        for s, end in ((-1, "Aft"), (1, "Fwd")):
            def between(a: float, b: float) -> tuple[float, float]:
                return min(s * a, s * b), max(s * a, s * b)
            out += [styled(_ring(BUSHING_OD, BORE, *between(SLOT / 2, BUSHING_X), y, weight_z), f"{bushing}_Counterweight_Bushing_{at}_{end}", dark),
                    styled(_washer(*between(RING_X - WASHER_T, RING_X - 0.02), y, weight_z), f"71907_Counterweight_Washer_{at}_{end}", dark),
                    styled(_snap_ring(*between(RING_X + 0.02, RING_X + RING_T - 0.02), y, weight_z), f"LW-14820_Retaining_Ring_{at}_{end}", dark)]
    if place == 2:
        out = [styled(p.rotate(bd.Axis.X, 180.0), p.label, p.color) for p in out]
    return with_motion(with_role(out, "crankshaft"), "crank")


def reach() -> float:
    """Farthest the ears stand from the crank axis."""
    return hypot(HOLES_APART / 2, EAR_HOLES_Z) + EAR_LOBE_R
