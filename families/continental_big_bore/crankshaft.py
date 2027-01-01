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


def _hull(aft, front, circles, *, taper=False):
    """One forged cheek from tangential circular pads, not separate pieces."""
    def profile(x, inset=0.):
        disks = [bd.Pos(y, z) * bd.Circle(r-inset) for y, z, r in circles]
        face = bd.make_hull([e for d in disks for e in d.edges()])
        return bd.Plane.YZ.offset(x) * face
    if not taper:
        return single_solid(bd.extrude(profile(aft), amount=front-aft), "cheek")
    # Modest reconstructed die-edge taper, with journals kept untouched.
    t = min(C.cheek_edge_depth, (front-aft)/4)
    sections = [profile(aft,C.cheek_edge_inset), profile(aft+t),
                profile(front-t), profile(front,C.cheek_edge_inset)]
    return single_solid(bd.Solid.make_loft([f.faces()[0].outer_wire() for f in sections],ruled=True), "tapered cheek")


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
    parts = [_cylinder(I.X_PROP_FLANGE_BACK, I.X_PROP_FLANGE_FRONT, S.prop_flange_od),
             _cylinder(I.X_PROP_FLANGE_FRONT-.5, I.X_PROP_FLANGE_FRONT+C.pilot_projection, C.pilot_od),
             _cylinder(lands[0][1]-.5, I.X_PROP_FLANGE_BACK+.5, C.nose_od),
             # The collar pocket and precise thrust stack stay unfrozen.
             _cylinder(lands[1][0]-.5, lands[0][1]+.5, S.main_journal_dia)]
    parts.extend(_cylinder(aft-.5, front+.5, S.main_journal_dia) for aft, front in lands[2:])
    rear_aft = lands[-1][0]
    parts.extend([_cylinder(rear_aft-C.rear_shoulder_length, rear_aft+.5, C.nose_od),
                  _cylinder(C.rear_stub_end, rear_aft-C.rear_shoulder_length+.5, C.rear_stub_od)])
    cuts = [_cylinder(C.nose_bore_aft, I.X_PROP_FLANGE_FRONT+C.pilot_projection+1., C.nose_bore)]
    for n in range(int(S.prop_bolt_count)):
        a = 2*math.pi*n/S.prop_bolt_count
        r = S.prop_bolt_circle_dia/2
        cuts.append(_cylinder(I.X_PROP_FLANGE_BACK-1., I.X_PROP_FLANGE_FRONT+1., S.prop_bolt_dia,
                              (r*math.cos(a), r*math.sin(a))))
    w = C.pin_width/2
    for bay in I.sandcast_crank_bays():
        front, rear = cyls[bay.front_cylinder], cyls[bay.rear_cylinder]
        pf, pr = front.crankpin_vec_yz, rear.crankpin_vec_yz
        parts.extend((_cylinder(front.x-w-.5, front.x+w+.5, S.crankpin_dia, pf),
                      _cylinder(rear.x-w-.5, rear.x+w+.5, S.crankpin_dia, pr)))
        # Axial overlaps are only Boolean joining stock, not mating clearances.
        main = (0., 0., C.main_cheek_radius)
        fc, rc = (*pf, C.pin_cheek_radius), (*pr, C.pin_cheek_radius)
        parts.append(_hull(front.x+w, bay.front_main_aft, (main, fc), taper=True))
        parts.append(_hull(bay.rear_main_front, rear.x-w, (main, rc), taper=True))
        lo, hi = rear.x+w, front.x-w
        parts.append(_hull(lo, hi, (fc, rc), taper=True))
        if bay.cheek_numbers[1] in (2, 5):
            mid = (lo+hi)/2
            t = C.hanger_blade_thickness/2
            for pair in _blade_centres(pf):
                # Add each as part of the same forging; separate moving masses
                # are explicitly not in this bare-shaft revision.
                parts.append(_hull(mid-t, mid+t,
                    ((0.,0.,C.main_cheek_radius), *((*p,C.hanger_lobe_radius) for p in pair))))
                for p in pair:
                    cuts.append(_cylinder(mid-t-1., mid+t+1., C.hanger_opening_dia, p))
    # Fuse all connected pieces at once; never discard stray solids.
    shaft = single_solid(parts[0].fuse(*parts[1:]), "bare crankshaft forging")
    shaft = single_solid(shaft.cut(*cuts), "crankshaft flange and openings")
    style(shaft, "continental_io520_sandcast_crankshaft_and_tubes", "forged_steel")
    ground = []
    turned = []
    for face in shaft.faces():
        x = face.center().X
        if face.geom_type == bd.GeomType.CYLINDER and face.radius is not None and min(abs(face.radius-S.main_journal_dia/2),
                abs(face.radius-S.crankpin_dia/2)) < 1.e-5:
            ground.append(face)
        elif x >= I.X_PROP_FLANGE_BACK-.1:
            turned.append(face)
    paint_faces(shaft, ground, "polished_steel")
    paint_faces(shaft, turned, "machined_steel")
    with_role(shaft, "crankshaft")
    return shaft


@model
def sandcast_bare_crankshaft():
    return build_crankshaft()
