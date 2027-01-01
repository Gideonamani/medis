"""Static early Sandcast six-throw crankshaft, IPC Fig. 7 item 1.

One continuous forging, not selectable journals/cheeks. 631716A2 is the
service assembly, not the bare forging part number. Read the component
research dossier before consuming provisional interface dimensions.
"""
from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core.materials import paint_faces, style
from core.part_roles import with_role
from core.shape_ops import single_solid
from families.continental_big_bore import interfaces as I
from families.continental_big_bore.spec import CONTINENTAL_520_CORE, SANDCAST_CRANK, Values

S = Values(CONTINENTAL_520_CORE, "Continental 520 core")
C = Values(SANDCAST_CRANK, "Sandcast crankshaft review")


def _cylinder(aft, front, dia, yz=(0., 0.)):
    if front <= aft:
        raise ValueError("invalid axial station")
    return bd.Solid.make_cylinder(dia / 2, front - aft,
        bd.Plane((aft, *yz), z_dir=(1, 0, 0)))


def _web(length, *, flying):
    """Local +Y aims at the pin on the -X face. Roll the perimeter after relieving the back."""
    a = C.pin_cheek_radius if flying else C.main_cheek_radius
    b = C.pin_cheek_radius
    u = -S.crank_radius if flying else 0.
    v = S.crank_radius
    # External tangents between the two round pads. Keep exact arcs for filleting.
    s = (a - b) / (v - u)
    t = math.sqrt(1 - s*s)
    p, q = (u + s*a, t*a), (v + s*b, t*b)
    pp, qq = (p[0], -p[1]), (q[0], -q[1])
    loop = bd.Wire([bd.Line(p, q), bd.ThreePointArc(q, (v+b, 0), qq),
                    bd.Line(qq, pp), bd.ThreePointArc(pp, (u-a, 0), p)])
    shape = bd.Solid.extrude(bd.Plane.YZ * bd.Face(loop), (length, 0, 0))
    # Full pad at the journal, inclined back toward the pin crown. The flying
    # cheek changes hands halfway across, with a full section between the falls.
    start = C.fall_start
    reach = v + b + 2
    # At the heel the slope starts beyond the opposite journal's root.
    ramps = ((length, start, v+b, C.flying_fall if flying else C.outer_fall),
             (0, v-start, u-a, C.flying_fall if flying else C.heel_fall))
    for x, y, tip, fall in ramps:
        sign = 1 if tip > y else -1
        slope = fall / abs(tip-y)
        wedge = bd.Polygon((x + sign*2, y - sign*2/slope),
                           (x - slope*(sign*reach-y), sign*reach),
                           (x + sign*2, sign*reach), align=None)
        tool = bd.Solid.extrude(bd.Pos(Z=-reach) * wedge.face(), (0, 0, 2*reach))
        shape = single_solid(shape.cut(tool), "cheek back relief")
    edges = [e for e in shape.edges() if e.bounding_box().size.Y + e.bounding_box().size.Z > 1e-5]
    return shape.fillet(C.edge_round, edges)


def _blade():
    """One thin wing with a radiused crown, in the local +Z direction."""
    root, tip, r = C.blade_root_half, C.blade_tip_half, C.blade_crown
    z = math.sqrt(r*r - tip*tip)
    foot = C.pin_cheek_radius / 2
    loop = bd.Wire([bd.Line((-root, foot), (-tip, z)), bd.ThreePointArc((-tip, z), (0, r), (tip, z)),
                    bd.Line((tip, z), (root, foot)), bd.Line((root, foot), (-root, foot))])
    t = C.hanger_blade_thickness
    blade = bd.Solid.extrude(bd.Plane.YZ.offset(-t/2) * bd.Face(loop), (t, 0, 0))
    blade = blade.fillet(C.blade_corner, [e for e in blade.edges().filter_by(bd.Axis.X) if e.center().Z > foot])
    return blade.fillet(C.blade_edge, blade.edges().filter_by(bd.Axis.X, reverse=True))


def _rim(solid, x, radius):
    return [e for e in solid.edges() if e.geom_type == bd.GeomType.CIRCLE
            and abs(e.center().X-x) < 1e-5 and abs(e.radius-radius) < 1e-5]


def _round_end(solid, x, radius, fillet):
    return solid.fillet(fillet, _rim(solid, x, radius))


def _front(lands):
    """Sandcast thrust shoulder and seal run, without a Permold drive gear."""
    back, face = I.X_PROP_FLANGE_BACK, I.X_PROP_FLANGE_FRONT
    flange = _cylinder(back, face, S.prop_flange_od)
    flange = flange.fillet(C.rim_round, flange.edges().filter_by(bd.GeomType.CIRCLE))
    thrust = lands[0][1]
    collar = _cylinder(thrust, thrust+C.thrust_width, C.thrust_od)
    collar = collar.fillet(C.rim_round, collar.edges().filter_by(bd.GeomType.CIRCLE))
    neck = single_solid(flange.fuse(
        _cylinder(face-.5, face+C.pilot_projection, C.pilot_od),
        _cylinder(C.nose_step, back+.5, C.nose_od),
        _cylinder(lands[1][0]-.5, C.nose_step+.5, S.main_journal_dia), collar), "nose")
    neck = _round_end(neck, back, C.nose_od/2, C.neck_fillet)
    return _round_end(neck, face+C.pilot_projection, C.pilot_od/2, C.rim_round)


def _port(aft, front, dia, yz=(0., 0.), *, both=False):
    """Cut with a 45 degree lead-in, from the aft face or both faces."""
    r, h = dia/2, C.mouth_break
    tool = _cylinder(aft-1, front + (1 if both else 0), dia, yz)
    for x, sign in ([(aft, 1), (front, -1)] if both else [(aft, 1)]):
        lead = bd.Solid.make_cone(r+h, r, h, bd.Plane((x, *yz), z_dir=(sign, 0, 0)))
        tool = single_solid(tool.fuse(lead), "bore lead")
    return tool


def _circle(radius, angle):
    return radius*math.cos(angle), radius*math.sin(angle)


def _end_cuts(lands):
    back, face = I.X_PROP_FLANGE_BACK, I.X_PROP_FLANGE_FRONT
    end = face+C.pilot_projection
    yield _cylinder(C.nose_bore_aft, end+1, C.nose_bore)
    yield bd.Solid.make_cone(C.nose_bore/2+C.mouth_break, C.nose_bore/2, C.mouth_break,
                             bd.Plane((end, 0, 0), z_dir=(-1, 0, 0)))
    # Governor transfer into the hollow nose at the split front support.
    x = (lands[0][0] + lands[1][1])/2
    yield bd.Solid.make_cylinder(C.transfer_dia/2, C.nose_od/2, bd.Plane((x, 0, 0)))
    for n in range(int(S.prop_bolt_count)):
        yz = _circle(S.prop_bolt_circle_dia/2, math.tau*n/S.prop_bolt_count)
        yield _port(back, face, S.prop_bolt_dia, yz, both=True)
    rear = C.rear_stub_end
    yield _port(rear, rear+C.rear_bore_depth, C.rear_bore)
    pitch = math.tau/C.gear_screw_count
    for n in range(int(C.gear_screw_count)):
        yield _port(rear, rear+C.gear_seat_depth, C.gear_screw_envelope, _circle(C.gear_hole_circle/2, n*pitch))
    yield _port(rear, rear+C.gear_seat_depth, C.dowel_seat, _circle(C.gear_hole_circle/2, pitch/2))


def _journal_mouth(x, yz, radius, direction):
    """Only the visible mouth. Stop short of the hollow core until the internal route is known."""
    y, z = yz
    dy, dz = direction
    origin = (x, y+(radius+1)*dy, z+(radius+1)*dz)
    return bd.Solid.make_cylinder(C.journal_port/2, C.port_depth+1,
                                  bd.Plane(origin, z_dir=(0, -dy, -dz)))


def _blade_centres(pin):
    """Provisional tangent pair on each flank of a flying cheek.

    The 90-degree orientation and hole positions are a reconstructed visual
    layout, not measured mounting geometry or a balanced damper design.
    """
    uy, uz = (v / S.crank_radius for v in pin)
    ty, tz = -uz, uy
    return tuple(tuple((sign*C.hanger_radial_station*ty + p*C.hanger_hole_half_pitch*uy,
                        sign*C.hanger_radial_station*tz + p*C.hanger_hole_half_pitch*uz)
                       for p in (-1, 1)) for sign in (-1, 1))


@memo
def build_crankshaft():
    lands = I.main_lands()
    cyls = I.cylinders()
    aft = lands[-1][0]
    shoulder = aft-C.rear_shoulder_length
    parts = [_front(lands), _cylinder(shoulder, aft+.5, C.nose_od),
             _round_end(_cylinder(C.rear_stub_end, shoulder+.5, C.rear_stub_od),
                        C.rear_stub_end, C.rear_stub_od/2, C.rim_round)]
    parts.extend(_cylinder(lo-.5, hi+.5, S.main_journal_dia) for lo, hi in lands[2:])
    cuts = list(_end_cuts(lands))
    for lo, hi in lands[2:]:
        for direction in ((1, 0), (-1, 0)):
            cuts.append(_journal_mouth((lo+hi)/2, (0, 0), S.main_journal_dia/2, direction))
    w = C.pin_width/2
    blade = _blade()
    for bay in I.sandcast_crank_bays():
        front, rear = cyls[bay.front_cylinder], cyls[bay.rear_cylinder]
        pf, pr = front.crankpin_vec_yz, rear.crankpin_vec_yz
        for st in (front, rear):
            parts.append(_cylinder(st.x-w-.5, st.x+w+.5, S.crankpin_dia, st.crankpin_vec_yz))
            y, z = st.crankpin_vec_yz
            for sign in (-1, 1):
                normal = (-sign*z/S.crank_radius, sign*y/S.crank_radius)
                cuts.append(_journal_mouth(st.x, (y, z), S.crankpin_dia/2, normal))
            cuts.append(_cylinder(bay.rear_main_front, bay.front_main_aft, C.pin_bore, st.crankpin_vec_yz))
        lo, hi = rear.x+w, front.x-w
        frame = bd.Rot(X=math.degrees(math.atan2(pf[1], pf[0])))
        first = _web(bay.front_main_aft-(front.x+w), flying=False)
        last = _web((rear.x-w)-bay.rear_main_front, flying=False)
        parts.extend((bd.Pos(X=front.x+w) * frame * first,
                      bd.Pos(X=rear.x-w) * frame * bd.Rot(Z=180) * last,
                      bd.Pos(X=lo) * frame * bd.Rot(X=180) * _web(hi-lo, flying=True)))
        if bay.cheek_numbers[1] in (2, 5):
            mid, t = (lo+hi)/2, C.hanger_blade_thickness/2
            for angle, pair in zip((180, 0), _blade_centres(pf)):
                parts.append(bd.Pos(X=mid) * frame * bd.Rot(X=angle) * blade)
                cuts.extend(_port(mid-t, mid+t, C.hanger_opening_dia, p, both=True) for p in pair)
    shaft = single_solid(parts[0].fuse(*parts[1:]), "bare crankshaft forging")
    # Roll the concave journal roots separately from the convex outside edges.
    roots = [e for e in shaft.edges() if e.geom_type == bd.GeomType.CIRCLE
             and e.length > 6*e.radius and min(abs(e.radius-r) for r in
             (S.crankpin_dia/2, S.main_journal_dia/2)) < 1e-5 and e.center().X <= lands[1][0]+1e-5]
    shaft = shaft.fillet(C.journal_fillet, roots)
    shaft = single_solid(shaft.cut(*cuts), "crankshaft flange and openings")
    style(shaft, "continental_io520_sandcast_crankshaft_and_tubes", "forged_steel")
    ground = []
    turned = []
    for face in shaft.faces():
        x = face.center().X
        if face.geom_type == bd.GeomType.CYLINDER and face.radius is not None and min(abs(face.radius-S.main_journal_dia/2),
                abs(face.radius-S.crankpin_dia/2)) < 1.e-5:
            ground.append(face)
        elif x >= lands[0][1] or x <= aft:
            turned.append(face)
    paint_faces(shaft, ground, "polished_steel")
    paint_faces(shaft, turned, "machined_steel")
    with_role(shaft, "crankshaft")
    return shaft


@model
def sandcast_bare_crankshaft():
    return build_crankshaft()
