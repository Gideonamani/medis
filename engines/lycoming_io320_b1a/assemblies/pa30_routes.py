"""PA-30 induction and ignition packaging routes. Dimensions in engine mm."""
from dataclasses import dataclass

import build123d as bd
from cad import model

from accessories.slick_4373 import geometry as slick_4373
from core.materials import Palette
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.assemblies.installation_datums import PA30Fit
from families.lycoming_parallel_valve import placement
from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly, oil_sump_accessory


@dataclass(frozen=True)
class Route:
    label: str
    path: bd.Edge | bd.Wire
    diameter: float
    bore: float = 0

    def solid(self):
        plane = bd.Plane(self.path @ 0, z_dir=self.path % 0)
        outer = bd.Wire.make_circle(self.diameter / 2, plane)
        inner = [bd.Wire.make_circle(self.bore / 2, plane)] if self.bore else []
        shape = bd.Solid.sweep(outer, self.path, inner)
        shape.label = self.label
        shape.color = bd.Color(Palette.STAINLESS_TUBE if self.bore else Palette.RUBBER_HOSE)
        return shape


# Moved to families.lycoming_parallel_valve.placement (#330, slice 4); the old names stay for this module's callers.
_point = placement._point
_connector = placement.connector


RUNNER_REACH = 121.0  # mm outboard of the sump outlet to the curve's first control point


def intake_endpoints(number):
    station = I.CYLINDERS[number]
    source = oil_sump_accessory.induction_outlet((number - 1) // 2, station.bank_sign)
    return source, _connector(station, cylinder_assembly.intake_connector())


def ignition_endpoints(fit, number, upper):
    # Four draft takeoffs per distributor shield projected from the archived
    # terminal pattern. This mapping does not assign firing order or timing.
    spec = slick_4373.S
    pose = fit.magneto(0 if upper else 1).component
    half = spec.terminal_pitch / 2
    offsets = (
        ((half, half), (half, -half), (-half, half), (-half, -half))
        if upper else
        ((-half, -half), (-half, half), (half, -half), (half, half))
    )
    u, v = offsets[number - 1]
    takeoff = _point(pose, (spec.distributor_offset + u, v, spec.frame_end + spec.cover_depth + 2))
    target = _connector(I.CYLINDERS[number], cylinder_assembly.spark_connector(1 if upper else -1))
    return takeoff, target


def _intake(number):
    source, (target, axis) = intake_endpoints(number)
    side = I.CYLINDERS[number].bank_sign
    # Keep the two planar seating faces distinguishable in tessellated exports.
    start = source + bd.Vector(0, side * .15, 0)
    end = target + axis * .15
    # It runs outboard low, below the lower plug and its lead, and turns up at the port.
    path = bd.Edge.make_bezier(start, start + bd.Vector(0, side * RUNNER_REACH, 0), end + axis * 86, end)
    return Route(f"Induction_runner_cyl_{number}", path, diameter=S.intake_runner_od, bore=S.intake_runner_bore)


def _smooth_wire(points, start_axis, end_axis):
    # Local Bezier handles keep each turn inside its corridor when an endpoint
    # or one of the neighboring legs moves.
    legs = [b - a for a, b in zip(points, points[1:])]
    directions = [
        bd.Vector(start_axis),
        *((a.normalized() + b.normalized()).normalized() for a, b in zip(legs, legs[1:])),
        bd.Vector(end_axis),
    ]
    lengths = [leg.length for leg in legs]
    handles = [lengths[0], *(min(a, b) for a, b in zip(lengths, lengths[1:])), lengths[-1]]
    segments = []
    for index, (a, b) in enumerate(zip(points, points[1:])):
        segments.append(bd.Edge.make_bezier(
            a, a + directions[index] * (handles[index] / 3),
            b - directions[index + 1] * (handles[index + 1] / 3), b,
        ))
    return bd.Wire(segments)


intake_route = _intake
smooth_wire = _smooth_wire
connector = _connector


def _ignition(fit, number, upper):
    source, (target, axis) = ignition_endpoints(fit, number, upper)
    side = I.CYLINDERS[number].bank_sign
    rear = (number - 1) // 2
    front = 1 - rear
    height = 151 + 24 * front if upper else -161 - 28 * front
    extent = 315 + 41 * front
    # First collect the leads behind the accessories, then run each bank above
    # or below the heads. The lower leads approach from outside the runners.
    far_bank = (side < 0) == upper
    rear_corridor = source.X - (70 if far_bank else 35) - 22 * front
    end = target + axis * .15
    points = [
        source,
        source + bd.Vector(-20, 0, 5 if upper else -5),
        bd.Vector(rear_corridor, source.Y * .55 if far_bank else source.Y, height * .72),
        bd.Vector(rear_corridor + 22, side * (extent - 30), height),
        bd.Vector(target.X - (39 if upper else 12), side * extent, height),
    ]
    if not upper and side > 0:
        # The front cable passes underneath its runner. The rear cable has
        # clearance aft of its runner and needs only one extra waypoint.
        if front:
            points.extend((
                bd.Vector(target.X, 269, -197),
                bd.Vector(target.X, 233, -176),
            ))
        else:
            points.append(bd.Vector(target.X - 30, 293, -150))
    points.extend((end + axis * (26 if upper else 16), end))
    path = _smooth_wire(points, (-1, 0, 0), -axis)
    level = "upper" if upper else "lower"
    return Route(f"Ignition_lead_cyl_{number}_{level}", path, diameter=S.ignition_lead_od)


def routes(fit=PA30Fit()):
    return tuple(_intake(number) for number in I.CYLINDERS) + tuple(
        _ignition(fit, number, upper) for upper in (True, False) for number in I.CYLINDERS
    )


@model
def pa30_routing_preview():
    return bd.Compound(label="IO-320-B1A PA-30 routing preview", children=[route.solid() for route in routes()])


if __name__ == "__main__":
    pa30_routing_preview()
