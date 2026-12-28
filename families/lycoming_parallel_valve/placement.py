"""Placement helpers every engine of the family uses to seat its accessories (issue #330, slice 4).

These lived in the IO-320-B1A's PA-30 installation modules (`installation_datums`, `pa30_accessories`, `pa30_routes`),
so the O-320-D2J imported PA-30 code to place its own magnetos, alternator, filter, breather, spark plugs and starter
ring. They take the engine's values as arguments here; the PA-30 modules keep their old names by calling them with
the IO-320-B1A's values, so the geometry each engine gets is unchanged.

The cylinder and starter-ring builders they call still live in the IO-320-B1A's folder until the cylinders move into
the family (#330, slice 6), so those are imported where they are used.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, radians, sin

import build123d as bd
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform

from core import castings as C
from core.materials import Palette
from core.part_motion import with_motion
from core.part_roles import with_role


# --- poses ------------------------------------------------------------------------------------------------------------

def rear_pose(x, yz, clock=0):
    """Component +Z points aft from its mounting face. Clock is about that axis."""
    return bd.Pos(x, *yz) * bd.Rot(Y=-90) * bd.Rot(Z=clock)


@dataclass(frozen=True)
class RearStack:
    """A part seated on a rear pad: the pad face at `x`, the part `depth` aft of it."""

    x: float
    yz: tuple[float, float]
    depth: float
    clock: float = 0

    @property
    def parent(self):
        return rear_pose(self.x, self.yz, self.clock)

    @property
    def component(self):
        return rear_pose(self.x - self.depth, self.yz, self.clock)


RING_FLANGE_Z, RING_WEB_T = 54.0, 7.0  # where the flange seats in the support, in its own frame, and its web


def ring_origin_x(prop_face_x: float) -> float:
    """Axial station of the starter ring support, from the propeller flange's front face."""
    return prop_face_x + .08 - RING_FLANGE_Z


def pinion_plane_x(prop_face_x: float) -> float:
    return ring_origin_x(prop_face_x) + 17.0


def belt_x(prop_face_x: float) -> float:
    """Axial station of the alternator or generator belt on the ring support's pulley."""
    return ring_origin_x(prop_face_x) - 13.0


def starter_sole_pose(interfaces, sole_center):
    """Register a starter's mounting sole (`sole_center`, in the starter's own frame) to the crankcase starter pad."""
    x = sum(interfaces.STARTER_PAD_X_RANGE) / 2
    y = sum(interfaces.STARTER_PAD_Y_RANGE) / 2
    tilt = interfaces.STARTER_PAD_TILT_DEG
    z = interfaces.STARTER_PAD_Z_INNER + (y - interfaces.STARTER_PAD_Y_RANGE[0]) * sin(radians(tilt))
    return bd.Pos(x, y, z) * bd.Rot(X=tilt) * bd.Pos(-bd.Vector(sole_center))


# --- labelled leaf parts ---------------------------------------------------------------------------------------------

def part(shape, label, color=Palette.MACHINED_ALUMINUM, many=False):
    """One labelled, coloured leaf: a single solid, or (with `many`) printed lettering of several."""
    solids = shape.solids()
    if many and len(solids) > 1:
        leaf = bd.Compound(list(solids))  # printed lettering: one leaf of several solids
    elif len(solids) != 1:
        raise ValueError(f"{label} must be one solid, got {len(solids)}")
    else:
        leaf = solids[0]
    leaf.label = label
    leaf.color = color if isinstance(color, bd.Color) else bd.Color(color)
    return leaf


def leaf_parts(shape):
    if shape.children:
        for child in shape.children:
            yield from leaf_parts(child)
    else:
        yield shape


def placed(model, pose, name, prefixes, *, turning=(), belt=""):
    """The leaves of `model` whose labels start with `prefixes`, moved by `pose` and renamed `<name>_<label>`. Those
    labelled in `turning`, which must all be there, turn with the belt drive `belt`."""
    missing = set(turning)
    leaves = []
    for item in leaf_parts(model):
        if item.label.startswith(prefixes):
            # Bake placement into the B-Rep so repeated variants retain distinct
            # occurrence names when the STEP exporter indexes their geometry.
            occurrence = BRepBuilderAPI_Transform(item.wrapped, pose.wrapped.Transformation(), True)
            moved = bd.Shape.cast(occurrence.Shape())
            leaves.append(part(moved, f"{name}_{item.label}", item.color or Palette.MACHINED_ALUMINUM, many=True))
            if item.label in turning:
                with_motion(leaves[-1], "belt", belt)
                missing.discard(item.label)
    if not leaves:
        raise ValueError(f"Missing exterior geometry for {name}")
    if missing:
        raise ValueError(f"{name}: no turning part {sorted(missing)}")
    return leaves


def axial_plate(name, pose, size, depth, opening, bolts, round_pad=False):
    """Draft flange with an open register and the traced clearance axes."""
    if round_pad:
        face = bd.Circle(size[0] / 2)
    else:
        face = bd.RectangleRounded(*size, min(size) * .15)
    plate = bd.extrude(face, amount=depth)
    holes = [C.cyl_along((0, 0, -1), (0, 0, depth + 1), opening)]
    holes.extend(C.cyl_along((u, v, -1), (u, v, depth + 1), dia) for u, v, dia in bolts)
    return part(plate.cut(*holes).moved(pose), name, Palette.CAST_ALUMINUM)


# --- cylinder-mounted points -----------------------------------------------------------------------------------------

def _point(pose, value):
    return (pose * bd.Vertex(*value)).center()


def connector(station, local):
    """A head-frame (point, axis) at the engine station `station`: the point and its unit axis in engine space."""
    from families.lycoming_parallel_valve import cylinder_assembly

    pose = cylinder_assembly.head_mount_pose(station)
    origin, axis = local
    point = _point(pose, origin)
    return point, (_point(pose, origin + axis) - point).normalized()


def spark_plugs(cylinders, plug):
    """Two spark plugs per cylinder in `cylinders` (number -> station).

    `plug` is one plug's [(name, solid, colour)] in the accessory's frame: origin on the seat, +X out to the lead."""
    from families.lycoming_parallel_valve import cylinder_assembly

    parts = []
    for number, station in cylinders.items():
        for side in (-1, 1):
            tip, axis = cylinder_assembly.spark_connector(side)
            seat = bd.Plane(tip - axis * cylinder_assembly.S.spark_terminal_reach, x_dir=axis, z_dir=(1, 0, 0))
            place = cylinder_assembly.head_mount_pose(station) * seat.location
            tag = f"REM38E_cyl_{number}_{'upper' if side > 0 else 'lower'}"
            parts += [with_role(part(solid.moved(place), f"{tag}_{name}", color), "cylinder", str(number)) for name, solid, color in plug]
    return parts


def lead_end(tip, axis, lead_od: float, name: str):
    """The end of an ignition lead at a plug's barrel: the 5/8-24 nut (3/4 in hexagon) over the barrel's thread, capped
    round the lead's ferrule, which stands out behind it (accessories/champion_rem38e `lead_stand_in`)."""
    tip = bd.Vector(tip)
    nut = C.cyl_along(tip - axis * 12.0, tip + axis * 4.0, 18.6).fuse(
        bd.extrude(bd.Plane(tip - axis * 6.0, z_dir=axis) * bd.RegularPolygon(19.05 / 2 / cos(radians(30)), 6), amount=9.0),
        C.cyl_along(tip + axis * 3.0, tip + axis * 21.8, 9.7))
    nut = nut.cut(C.cyl_along(tip - axis * 13.0, tip + axis * 0.3, 16.0), C.cyl_along(tip, tip + axis * 23.0, lead_od + 0.4))
    return part(nut, name, Palette.MACHINED_STEEL)


# --- crank and accessory-housing parts -------------------------------------------------------------------------------

def ring_on_crank(prop_face_x: float, crank_deg: float, bushings, *, prop_flange_od: float, prop_flange_bcd: float,
                  rotation_sign: int):
    """74414 support + 72566 ring gear bolted to the crank flange, turned with the crank.

    The support is clamped between the crank flange and the propeller spacer and its bores sit over the drive
    bushings, so it turns with the crankshaft. Pass the crank angle given to the crankshaft builder and the engine's
    `PROP_FLANGE_BUSHINGS`, so the bores line up with the bushings at every pose.
    """
    from families.lycoming_parallel_valve import starter_ring_gear

    model = starter_ring_gear.build_ring()
    # Remove the archived draft hub hole pattern and recut the installed support
    # with a clean hub land on the engine's indexed Type 2 prop flange stations.
    support, hub, ring = list(leaf_parts(model))
    blank = C.cyl_along((0, 0, RING_FLANGE_Z), (0, 0, RING_FLANGE_Z + RING_WEB_T - .4), 152.0)
    support = support.fuse(blank, hub)
    # The short aft lip clears the current split-spine envelope at every index.
    aft_lip = C.cyl_along((0, 0, -26), (0, 0, -18.2), 196)
    bores = [aft_lip, C.cyl_along((0, 0, RING_FLANGE_Z - 3), (0, 0, RING_FLANGE_Z + RING_WEB_T + 2), 62.0),
             C.cyl_along((0, 0, -26), (0, 0, RING_FLANGE_Z), prop_flange_od + .6)]
    for bushing in bushings:
        angle = radians(bushing.clock_cw_from_pin1_deg)
        radius = prop_flange_bcd / 2
        u, v = -radius * sin(angle), -radius * cos(angle)
        bores.append(C.cyl_along((u, v, RING_FLANGE_Z - 4), (u, v, RING_FLANGE_Z + RING_WEB_T + 2), bushing.od + .35))
    installed = bd.Rot(X=rotation_sign * crank_deg) * bd.Pos(X=ring_origin_x(prop_face_x)) * bd.Rot(Y=90)
    return with_motion(with_role([
        part(support.cut(*bores).moved(installed), "74414_support_Type2_prop_flange", Palette.DARK_CAST_GRAY),
        part(ring.moved(installed), "72566_149_tooth_visual_ring", Palette.GEAR_STEEL),
    ], "starter_ring"), "crank")


def breather(x_accessory_back: float):
    """Draft breather elbow on the accessory housing."""
    x = x_accessory_back - 9.08
    origin = bd.Vector(x, 35, 140)
    path = bd.Spline(origin, origin + bd.Vector(-18, 0, 0),
                     origin + bd.Vector(-28, 8, 9), origin + bd.Vector(-31, 21, 18),
                     tangents=[(-1, 0, 0), (0, 1, .6)])
    section = bd.Plane(origin, z_dir=path % 0) * (bd.Circle(7.5) - bd.Circle(5.5))
    elbow = bd.sweep(section, path=path)
    hex_face = bd.Plane(origin, z_dir=(-1, 0, 0)) * (bd.RegularPolygon(12, 6) - bd.Circle(5.5))
    root = bd.extrude(hex_face, amount=6)
    return with_role([part(elbow.fuse(root), "breather_draft_elbow", Palette.STAINLESS_TUBE)], "breather")
