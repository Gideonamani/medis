"""Cylinder-side baffling, PA-30 left-side stacks and a harness clamp study."""
import build123d as bd
from cad import model

from core.castings import cyl_z
from core.materials import Palette
from core.primitives import label_shape
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly

SYSTEM_TAG = "exhaust"
EXPLODE_VECTOR = (0, 0, -95)


def _cylinder_point(pose, point):
    return (pose * bd.Vertex(*point)).center()


def stack_mate(number):
    """Engine-world flange frame from the cylinder's modeled exhaust gasket."""
    pose = cylinder_assembly.cylinder_mount_pose(I.CYLINDERS[number])
    local, direction, bolts = cylinder_assembly.exhaust_connector()
    origin = _cylinder_point(pose, local)
    axis = (_cylinder_point(pose, local + direction) - origin).normalized()
    hole_offsets = tuple(_cylinder_point(pose, bolt) - origin for bolt in bolts)
    u = hole_offsets[0].normalized()
    return bd.Plane(origin, x_dir=u, z_dir=axis), tuple(h.length for h in hole_offsets)


# PA-30 23850 stack shapes: (cylinder, tail length, tail drop, lateral offset, label,
# early lateral, first-bend depth). Offsets are +Y in engine mm. Front stacks run deep
# and outboard; rear stacks tuck inboard above them. No. 3's exhaust port sits between
# the No. 1 runner (forward, low) and the No. 3 runner (aft), so its stack makes a
# shallow first bend inboard and passes between them (`scripts/check_io320_plumbing.py`).
# Illustrative packaging, see research/11 and research/14.
PA30_STACKS = (
    (1, 420, 155, -63, "23850-008_front", 0, 104),
    (2, 420, 155, 63, "23850-010_front", 0, 104),
    (3, 242, 70, 55, "23850-011_rear", 70, 85),
    (4, 242, 65, -27, "23850-012_rear", 0, 104),
)
STACK_FLANGE_DEPTH = 5.5


def stack_path(number, tail_length, tail_drop, lateral, early_lateral=0, first_bend=104):
    """Swept centerline of one formed stack, from the flange face to the open tail.

    `early_lateral` moves the first bend sideways and `first_bend` sets its depth below
    the flange, so a stack can clear the induction runners before it turns aft.
    """
    plane, _ = stack_mate(number)
    root = plane.origin
    axis = plane.z_dir
    start = root + axis * STACK_FLANGE_DEPTH
    end = root + bd.Vector(-tail_length, lateral, -tail_drop)
    bend = end + bd.Vector(tail_length * .60, 0, 0)
    if not early_lateral:
        return bd.Edge.make_bezier(start, start + axis * first_bend, bend, end)
    # An extra control keeps the stack square to its flange before it moves sideways.
    return bd.Edge.make_bezier(
        start, start + axis * (first_bend / 2), start + axis * first_bend + bd.Vector(0, early_lateral, 0),
        bend, end
    )


def build_stack(number, tail_length, tail_drop, lateral, name, early_lateral=0, first_bend=104):
    plane, bolt_radii = stack_mate(number)
    tube_od = S.nacelle_exhaust_od
    radius = tube_od / 2
    plate = bd.Circle(radius + 6) + bd.SlotCenterToCenter(sum(bolt_radii), 17)
    plate -= bd.Circle(radius - S.nacelle_exhaust_wall)
    for x in (bolt_radii[0], -bolt_radii[1]):
        plate -= bd.Pos(X=x) * bd.Circle(3.3)
    flange = bd.extrude(plane * plate, amount=STACK_FLANGE_DEPTH)
    path = stack_path(number, tail_length, tail_drop, lateral, early_lateral, first_bend)
    tube_section = bd.Plane(path @ 0, z_dir=plane.z_dir)
    pipe = bd.Solid.sweep(
        bd.Wire.make_circle(radius, tube_section), path,
        [bd.Wire.make_circle(radius - S.nacelle_exhaust_wall, tube_section)],
    )
    return [
        label_shape(flange, f"{name}_two_bolt_flange", Palette.DARK_STEEL),
        label_shape(pipe, f"{name}_formed_stack", Palette.STAINLESS_TUBE),
    ]



def build_exhaust_stacks():
    """Early PA-30 port bank in the engine frame, without airframe hangers."""
    parts = [
        *build_stack(2, 420, 155, 63, "23850-010_front"),
        *build_stack(4, 242, 65, -27, "23850-012_rear"),
    ]
    return bd.Compound(label="Early PA-30 left bank exhaust stack study", children=parts)


def _side_sheet(front, width):
    # The panel is local to its rocker-cover station. Each upper lip carries
    # a replaceable seal and the scallops preserve a viewing/service opening.
    wall = S.nacelle_baffle_wall
    edge = width / 2
    hand = 1 if front else -1
    panel = bd.Polygon(
        (-edge, 14), (-.75 * edge, 20), (-.48 * edge, 38), (.57 * edge, 38),
        (.79 * edge, 24), (edge, 24), (edge, 83), (-edge, 83), align=None,
    )
    panel -= bd.Pos(hand * (.83 * edge), 32) * bd.Circle(2.3)
    panel -= bd.Pos(-hand * (.78 * edge), 28) * bd.Circle(2.3)
    plane = bd.Plane((0, 0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    upright = bd.extrude(plane * panel, amount=wall)
    # A narrow folded return stiffens the center of the long upper edge.
    return_flange = bd.Pos(0, 3.2, 82.4) * bd.Box(width - 5, 7.0, 1.2)
    sheet = upright.fuse(return_flange)
    seal = bd.Pos(0, -1.7, 83 + S.nacelle_baffle_seal_height / 2) * bd.Box(
        width - 1, 2.4, S.nacelle_baffle_seal_height
    )
    return sheet, seal


def build_bank_baffles():
    """Two contoured side sheets at the shared bank pitch, in a local bench pose."""
    pitch = abs(I.CYLINDERS[2].x - I.CYLINDERS[4].x)
    width = pitch - 2.0
    parts = []
    for front in (True, False):
        sheet, seal = _side_sheet(front, width)
        title = "front" if front else "rear"
        position = bd.Pos(X=pitch / 2 if front else -pitch / 2)
        parts.extend((label_shape(position * sheet, f"Baffle_{title}_side_sheet", Palette.CAST_ALUMINUM),
                      label_shape(position * seal, f"Baffle_{title}_cowl_seal", "#802d24")))
    return bd.Compound(label="PA-30 bank cooling baffle study", children=parts)


def build_harness_clamp():
    """Draft cushioned loop with two offset ears and a mounting hole."""
    radius = S.nacelle_harness_clamp_id / 2
    liner_radius = radius + 1.2
    outer = liner_radius + 1.0
    opening = bd.Pos(outer / 2 + 1, 0, 0) * bd.Box(outer + 2, 3.8, 14)
    liner = cyl_z(-6, 6, 2 * liner_radius).cut(cyl_z(-7, 7, 2 * radius), opening)
    strap = cyl_z(-5, 5, 2 * outer).cut(cyl_z(-6, 6, 2 * liner_radius), opening)
    ear_outline = (
        (outer - 2, 2.3), (outer - .6, 2.7), (outer + 3, .45), (outer + 9, .45),
        (outer + 9, 1.45), (outer + 3, 1.45), (outer - .65, 3.8), (outer - 2, 3.3),
    )
    ears = [bd.extrude(bd.Pos(Z=-5) * bd.Polygon(
        *((x, sign * y) for x, y in ear_outline), align=None
    ), dir=(0, 0, 1), amount=10) for sign in (-1, 1)]
    fastener = bd.Solid.make_cylinder(2.2, 2 * outer + 2,
                                     bd.Plane((outer + 6, -outer - 1, 0), z_dir=(0, 1, 0)))
    strap = strap.fuse(*ears).cut(fastener, cyl_z(-6, 6, 2 * liner_radius))
    return bd.Compound(label="Cushioned two-lead loop clamp study", children=[
        label_shape(strap, "Harness_loop_clamp_strap", Palette.DARK_STEEL),
        label_shape(liner, "Harness_loop_clamp_cushion", Palette.RUBBER_HOSE),
    ])


@model
def pa30_exhaust_stacks():
    return build_exhaust_stacks()


@model
def pa30_bank_baffles():
    return build_bank_baffles()


@model
def pa30_harness_clamp():
    return build_harness_clamp()


if __name__ == "__main__":
    pa30_exhaust_stacks()
    pa30_bank_baffles()
    pa30_harness_clamp()
