"""Tessellate the source CAD and bake a teaching pose from its assembly datums."""

import math
import struct
from itertools import islice

import build123d as bd

from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.subassemblies import camshaft, cylinder_assembly as head
from families.lycoming_parallel_valve.cranktrain import crankshaft, piston_rod


def world(point):
    x, y, z = point
    return x / 1000, z / 1000, -y / 1000


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def times(a, factor):
    return tuple(x * factor for x in a)


def quat_x(angle):
    return math.sin(angle / 2), 0, 0, math.cos(angle / 2)


def spin_x(point, angle):
    x, y, z = point
    cos, sin = math.cos(angle), math.sin(angle)
    return x, cos*y - sin*z, sin*y + cos*z


def axis_rotation(first, last):
    a, b = [times(v, 1 / math.hypot(*v)) for v in (first, last)]
    cross = (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])
    q = (*cross, 1 + sum(x*y for x, y in zip(a, b)))
    return times(q, 1 / math.hypot(*q))


def rotate(q, point):
    x, y, z, w = q
    a, b, c = point
    t = (2*(y*c-z*b), 2*(z*a-x*c), 2*(x*b-y*a))
    u, v, s = t
    return add(add(point, times(t, w)), (y*s-z*v, z*u-x*s, x*v-y*u))


def cylinder_frame(station, point):
    x, y, z = point
    return (station.x - station.bank_sign*x) / 1000, y / 1000, -(station.deck_y + station.bank_sign*z) / 1000


def rod_pose(station, degrees):
    _, y, z = spin_x((0, *station.crankpin_vec_yz), math.radians(I.CRANK_ROTATION_SIGN * degrees))
    span = station.bank_sign * math.sqrt(S.conrod_length**2 - z**2)
    return world((station.x, y, z)), math.atan2(-z, span), world((station.x, y + span, 0))


def rocker_mesh_source(pivot, tip, socket):
    """Rocker teaching profile built on the source head's three exact datums."""
    x, y, z = pivot
    # The source rocker socket includes a spherical face OCCT cannot
    # triangulate. Use a simple web while retaining the same lever geometry.
    with bd.BuildSketch(bd.Plane.YZ.offset(x - 4.4)) as profile:
        for _, py, pz, radius in ((*pivot, 10.4), (*tip, 4), (*socket, 5)):
            with bd.Locations((py, pz)):
                bd.Circle(radius)
        bd.make_hull()
    body = bd.extrude(profile.sketch, amount=8.8)
    bore = head._between(S.head_rocker_arm_bush_bore / 2, (x - 6, y, z), (x + 6, y, z))
    return body - bore


class OperatingCore:
    # Five crank degrees per sample. The source CAD cam profile supplies lift;
    # these baked tracks make playback independent of Python and OCCT.
    angles = tuple(range(0, 721, 5))

    def __init__(self, bake):
        self.bake = bake
        self.tracks = []
        self.key_times = tuple(angle / 90 for angle in self.angles)
        self.visible = []
        self.doc = bake.doc
        self.materials = {}
        self.triangle_count = 0

    def mesh(self, shapes, transform=world, color=(.37, .46, .56)):
        positions, indices = [], []
        for shape in shapes:
            if not shape.is_valid or any(solid.volume <= 0 for solid in shape.solids()):
                raise ValueError(f"Invalid CAD shape: {shape.label}")
            vertices, triangles = shape.tessellate(.30, .25)
            offset = len(positions)
            positions.extend(transform(tuple(v)) for v in vertices)
            indices.extend(offset + i for tri in triangles for i in tri)
        if not positions or not indices:
            raise ValueError("Operating part has no triangles")
        self.triangle_count += len(indices) // 3
        positions_id = self.bake.accessor((v for p in positions for v in p), 3)
        fmt, component = ("H", 5123) if max(indices) < 65535 else ("I", 5125)
        data = struct.pack(f"<{len(indices)}{fmt}", *indices)
        views = self.doc["bufferViews"]
        accessors = self.doc["accessors"]
        views.append({"buffer": 0, "byteOffset": len(self.bake.binary), "byteLength": len(data), "target": 34963})
        self.bake.binary.extend(data + b"\x00" * (-len(data) % 4))
        accessors.append({"bufferView": len(views)-1, "componentType": component, "count": len(indices), "type": "SCALAR"})
        if color not in self.materials:
            self.materials[color] = len(self.doc["materials"])
            self.doc["materials"].append({"pbrMetallicRoughness": {
                "baseColorFactor": [*color, 1], "metallicFactor": .44, "roughnessFactor": .48}})
        mesh = len(self.doc["meshes"])
        self.doc["meshes"].append({"primitives": [{"attributes": {"POSITION": positions_id},
                                                    "indices": len(accessors)-1, "material": self.materials[color]}]})
        return mesh

    def part(self, name, label, group, mesh, translation=None, rotation=None):
        if name in self.bake.names:
            index = self.bake.names[name]
        else:
            index = len(self.doc["nodes"])
            self.bake.names[name] = index
            self.doc["nodes"].append({})
            self.bake.scene["nodes"].append(index)
            self.bake.parts.append({"id": name, "label": label, "group": group,
                                    "description": "Internal operating assembly."})
        node = {"name": name, "mesh": mesh, "extras": {"cad_part_id": name}}
        if translation is not None:
            node["translation"] = translation
        if rotation is not None:
            node["rotation"] = rotation
        self.doc["nodes"][index] = node
        self.visible.append(name)
        return index

    def track(self, index, path, values):
        self.doc["nodes"][index][path] = values[0]
        self.tracks.append((index, path, self.key_times, values, "LINEAR"))

    def shaft(self, index, pivot, angles):
        self.track(index, "rotation", [quat_x(angle) for angle in angles])
        if pivot != (0, 0, 0):
            self.track(index, "translation", [sub(pivot, spin_x(pivot, angle)) for angle in angles])

    def bottom_end(self):
        crank = crankshaft.build_crankshaft()
        body = [shape for shape in crank.children if shape.label.startswith("crankshaft_forging")]
        if len(body) != 1:
            raise ValueError("Crank forging could not be identified")
        name = next(name for name in self.bake.names if name.startswith("crankshaft_forging"))
        self.part(name, "Complete crankshaft", "crankcase", self.mesh(body))
        timing_parts = [shape for shape in crank.children if shape not in body
                        and not shape.label.startswith("prop_bushing")]
        group = "timing-train"
        index = self.part("crank-timing-drive", "Crank drive gear and shaft hardware", group, self.mesh(timing_parts))
        self.shaft(index, (0, 0, 0), [math.radians(I.CRANK_ROTATION_SIGN*a) for a in self.angles])

        cam = self.part("camshaft-and-gear", "Camshaft and cam gear", group,
                        self.mesh(camshaft.build_camshaft().children, color=(.39, .31, .19)))
        self.shaft(cam, world((0, 0, camshaft.CAM_Z)), [math.radians(camshaft.cam_rotation_deg(a)) for a in self.angles])
        for i, center in enumerate(I.IDLER_GEAR_CENTERS_YZ):
            parts = camshaft._idler(i, 0)
            rotating = self.part(f"timing-idler-{i+1}", f"Timing idler {i+1}", group, self.mesh(parts[:2]))
            self.part(f"timing-idler-support-{i+1}", f"Timing idler {i+1} support", group, self.mesh(parts[2:]))
            ratio = -I.CRANK_ROTATION_SIGN * I.CRANK_GEAR_TEETH / I.IDLER_GEAR_TEETH
            self.shaft(rotating, world((0, *center)), [math.radians(a * ratio) for a in self.angles])

        piston_mesh = self.mesh(piston_rod.build_piston_unit().children, color=(.65, .69, .73))
        rod_mesh = self.mesh(piston_rod.build_conrod_unit().children, color=(.33, .42, .52))
        for number, station in I.CYLINDERS.items():
            crank_points, angles, wrist_points = zip(*(rod_pose(station, angle) for angle in self.angles))
            assert all(math.isclose(math.dist(p, w)*1000, S.conrod_length, abs_tol=1e-7)
                       for p, w in zip(crank_points, wrist_points))
            group = f"cylinder-{number}"
            rod = self.part(f"cyl-{number}-connecting-rod", f"Cylinder {number} connecting rod",
                            group, rod_mesh, crank_points[0], quat_x(angles[0]))
            piston = self.part(f"cyl-{number}-piston", f"Cylinder {number} piston, rings and wrist pin", group,
                               piston_mesh, wrist_points[0], quat_x(math.pi if station.bank_sign < 0 else 0))
            self.track(rod, "translation", crank_points)
            self.track(rod, "rotation", [quat_x(a) for a in angles])
            self.track(piston, "translation", wrist_points)

    def valve_gear(self):
        layout = head.CLEARANCE_REVIEW_ROCKER_BOX
        shaft_parts = list(islice(head._rocker_gear(layout), 7))
        for number, station in I.CYLINDERS.items():
            group = f"cylinder-{number}"

            def frame(p):
                return cylinder_frame(station, p)

            self.part(f"cyl-{number}-rocker-shaft", f"Cylinder {number} rocker shaft and supports",
                      group, self.mesh(shaft_parts, frame))
            for valve_index, x in enumerate(head.VALVE_X):
                side = "intake" if valve_index == 0 else "exhaust"
                prefix = f"cyl-{number}-{side}"
                label = f"Cylinder {number} {side}"
                i = valve_index + 1
                guide_index = min(range(len(I.TAPPET_BOSS_DX)),
                                  key=lambda j: abs(-station.bank_sign*x - I.TAPPET_BOSS_DX[j]))
                ball = [world(camshaft.tappet_socket_center(number, guide_index, a)) for a in self.angles]
                base_index = min(range(len(self.angles)), key=lambda k: -station.bank_sign * ball[k][2])
                base_angle = self.angles[base_index]
                base_ball = ball[base_index]
                tappet = camshaft._tappet(number, guide_index, 0)
                index = self.part(prefix + "-tappet", label + " hydraulic tappet", group, self.mesh(tappet.children))
                self.track(index, "translation", [sub(point, ball[0]) for point in ball])

                first, last = head._shroud_endpoints(x, layout)
                direction = sub(last, first)
                socket = add(last, times(direction, .25 / math.hypot(*direction)))
                pivot = (x, head.SHAFT_Y, layout.shaft_z)
                arm = sub(socket, pivot)
                tip = (x, head.VALVE_Y, layout.valve_tip + (head.EXHAUST_CAP_HEIGHT if i == 2 else 0))
                pivot_world, rest_socket = frame(pivot), frame(socket)
                rod_length = math.dist(rest_socket, base_ball)
                rocker_angles, sockets, lifts = [], [], []
                for point in ball:
                    # Find the local rocker angle keeping the two pushrod ball
                    # centers the same distance apart, near the assembled pose.
                    low, high = -.65, .65
                    def socket_at(angle):
                        return frame(add(pivot, spin_x(arm, angle)))

                    def error(angle):
                        return math.dist(socket_at(angle), point) - rod_length

                    direction = 1 if error(high) > error(low) else -1
                    if error(low) * error(high) > 0:
                        raise ValueError(f"{label}: pushrod cannot reach rocker")
                    for _ in range(30):
                        mid = (low + high) / 2
                        if direction * error(mid) > 0:
                            high = mid
                        else:
                            low = mid
                    angle = (low + high) / 2
                    rocker_angles.append(-station.bank_sign*angle)
                    sockets.append(socket_at(angle))
                    delta = add(pivot, spin_x(sub(tip, pivot), angle))[2] - tip[2]
                    lifts.append(delta)
                assert max(abs(math.dist(s, b) - rod_length) for s, b in zip(sockets, ball)) < 1e-7
                assert max(abs(rocker_angles[base_index]), abs(lifts[base_index])) < 1e-6
                rocker = self.part(prefix + "-rocker", label + " rocker arm", group,
                                   self.mesh([rocker_mesh_source(pivot, tip, socket)], frame))
                self.shaft(rocker, pivot_world, rocker_angles)

                pushrod_mesh = head._review_pushrod(x, bd.Vector(socket), number, base_angle)
                pushrod = self.part(prefix + "-pushrod", label + " pushrod", group, self.mesh([pushrod_mesh], frame))
                rest_axis = sub(rest_socket, base_ball)
                rotations = [axis_rotation(rest_axis, sub(s, b)) for s, b in zip(sockets, ball)]
                self.track(pushrod, "rotation", rotations)
                self.track(pushrod, "translation", [sub(point, rotate(q, base_ball)) for q, point in zip(rotations, ball)])

                hardware = head._valve_hardware(valve_index, layout)
                springs = [p for p in hardware if p.label.endswith(("inner_spring", "outer_spring"))]
                fixed = [p for p in hardware if p.label in {f"{side}_{part}" for part in ("seat", "guide", "lower_spring_seat")}]
                moving = [p for p in hardware if p not in fixed and p not in springs]
                self.part(prefix + "-seat-guide", label + " valve seat and guide", group, self.mesh(fixed, frame))
                index = self.part(prefix + "-valve", label + " valve and retainer", group, self.mesh(moving, frame))
                closed_tip = max(lifts)
                # The CAD mesh is authored with its valve seated. Clamp the
                # follower travel at the seat while preserving the rocker pose.
                valve_travel = [min(lift, 0) for lift in lifts]
                if min(valve_travel) >= -.1 or closed_tip < -.1:
                    raise ValueError(f"{label}: did not observe open and closed valve")
                self.track(index, "translation", [(0, 0, -station.bank_sign*d/1000) for d in valve_travel])
                anchor = frame((x, head.VALVE_Y, head.SPRING_SEAT_Z))[2]
                span = layout.valve_tip - 5 - head.SPRING_SEAT_Z
                index = self.part(prefix + "-springs", label + " valve springs", group, self.mesh(springs, frame))
                scale = [1 + d / span for d in valve_travel]
                self.track(index, "scale", [(1, 1, s) for s in scale])
                self.track(index, "translation", [(0, 0, anchor*(1-s)) for s in scale])

    def build(self):
        self.valve_gear()
        self.bottom_end()
        print(f"Operating core: {len(self.visible)} selectable parts, {self.triangle_count:,} source CAD triangles", flush=True)
        return self
