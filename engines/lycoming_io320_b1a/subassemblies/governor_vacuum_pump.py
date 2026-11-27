"""PA-30 governor and vacuum pump component pair.

Lycoming 9525 indicates rear governor and AN vacuum provision. Hartzell
Manual 130B lists F-6-3A for Twin Comanche PA-30, IO-320-B1A. RAPCO's
application chart includes 211CC for a PA-30 IO-320-B entry. Both are
reference variants. Serial-specific effectivity and mating interfaces are
unresolved. F-6-3S photos support family-level governor features only;
the identified 211CC photos inform the dark shell, seams and port aspect.
https://www.ebay.com/itm/335941877358
https://www.ebay.com/p/657189147
Shaft, flyweights, spool and vane rotor are schematic.
https://www.lycoming.com/engines/9525
https://www.scribd.com/document/634597683/Untitled
https://www.aircraftspruce.com/catalog/pdf/RapcoComplete.pdf
"""

from copy import copy

import build123d as bd

from engines.lycoming_io320_b1a.subassemblies.fuel_distribution import (
    BRASS, CAST, RUBBER, STEEL, compound, cylinder, export_views, hex_body, radial, ring,
)


def base(side, opening, thickness):
    plate = bd.extrude(bd.RectangleRounded(side, side, 10), amount=thickness)
    for x in (-side*.34, side*.34):
        for y in (-side*.34, side*.34):
            plate -= bd.Pos(x,y)*cylinder(7,-1,thickness+2)
    return plate-cylinder(opening,-1,thickness+2)


def build_pair(exploded=False):
    governor = base(74, 23, 8)
    governor += bd.loft([
        bd.Pos(x, 0, z) * bd.RectangleRounded(width, depth, radius)
        for x, z, width, depth, radius in (
            (-6, 7, 60, 55, 16), (-8, 20, 64, 58, 17),
            (-12, 46, 75, 58, 18), (-8, 61, 69, 55, 17),
        )
    ], ruled=True)
    governor += ring(58,36,58,9)
    governor += radial(cylinder(48, 29, 22), 180, 34)
    governor -= cylinder(36,18,52)
    control_axis = bd.Pos(18, 0, 20) * bd.Rot(Y=90)
    governor += control_axis * ring(32, 16, 0, 16)
    for y in (-12,12):
        governor += bd.Pos(-25,y,50)*cylinder(14,0,11)
    cap_z = 82 if exploded else 67
    lever_z = 36 if exploded else 24
    governor_parts = [
        ("F_6_3A_governor_body_study", governor, "#404341"),
        ("governor_pilot_valve_and_drive_shaft", cylinder(12, -16, 95), STEEL),
        ("flyweight_carrier", cylinder(31, 60, 6), STEEL),
        ("governor_top_cover", cylinder(64, cap_z, 5), CAST),
        ("governor_side_gear_cover", radial(cylinder(46,50,5),180,34), CAST),
        ("control_lever_hub", control_axis * cylinder(25,lever_z-3,6), STEEL),
        ("external_speed_setting_lever", control_axis * bd.Pos(9, 0, lever_z+3) *
         bd.extrude(bd.SlotOverall(49,11),amount=4), STEEL),
    ]
    for index, (offset, height) in enumerate(((15, 34), (0, 49), (-15, 34), (0, 19)), 1):
        governor_parts.append((f"side_cover_screw_{index}", bd.Pos(Y=offset) *
                               radial(hex_body(3.4,55,2.4),180,height), STEEL))
    spring_axis = control_axis * bd.Pos(Z=16)
    spring_path = bd.Helix(2, 8, 11.75)
    spring_profile = bd.Plane(origin=spring_path @ 0, z_dir=spring_path % 0) * bd.Circle(.72)
    governor_parts.append(("external_return_spring", spring_axis *
                            bd.sweep(spring_profile, path=spring_path), STEEL))
    for x in (-12,12):
        governor_parts.append((f"flyweight_{x}", bd.Pos(x,0,71)*bd.Box(8,9,10), STEEL))

    pump = base(71, 21, 7) + ring(69, 56, 7, 42)
    pump += ring(73, 56, 9, 3) + ring(72, 56, 45, 3)
    for angle in range(0,360,90):
        at = bd.Rot(Z=angle)*bd.Pos(X=28)
        pump += at*cylinder(10,44,5)
    for angle, z in ((90,40),(90,14)):
        boss = radial(ring(24,11,33,13),angle,z)
        pump += boss
        pump -= radial(cylinder(11,26,21),angle,z)
    straight_fitting = radial(hex_body(8,46,8) + ring(10,6,54,12), 90, 40)
    elbow_path = bd.Spline((0,46,14), (0,60,14), (0,67,8), (0,67,-2),
                          tangents=[(0,1,0), (0,0,-1)])
    elbow_plane = bd.Plane(origin=elbow_path @ 0, z_dir=elbow_path % 0)
    elbow = bd.sweep(elbow_plane * (bd.Circle(5) - bd.Circle(3)), path=elbow_path)
    shaft = cylinder(13,-16,60)
    rotor = cylinder(36,14,29) - cylinder(13,13,31)
    vanes = []
    for i, angle in enumerate(range(0,360,60),1):
        blade = bd.Rot(Z=angle)*bd.Pos(21,0,28.5)*bd.Box(13,3.2,29)
        rotor -= bd.Rot(Z=angle)*bd.Pos(21,0,28.5)*bd.Box(13.4,3.5,30)
        vanes.append((f"carbon_vane_{i}",blade,RUBBER))
    pump_parts = [
        ("211CC_vacuum_pump_body_study",pump,"#303431"),
        ("vacuum_drive_shaft",shaft,STEEL),
        ("straight_vacuum_fitting",straight_fitting,STEEL),
        ("elbow_vacuum_fitting",elbow,BRASS),
        ("eccentric_rotor_study",rotor,STEEL),
        ("vacuum_pump_rear_cover",cylinder(72,73 if exploded else 49,5),"#454744"),
        ("breakaway_drive_coupling_study",ring(25,13,-11,10),BRASS),
        *vanes,
    ]
    parts = [(n,bd.Pos(X=-65)*s,c) for n,s,c in governor_parts]
    parts += [(n,bd.Pos(X=65)*s,c) for n,s,c in pump_parts]
    return compound(parts,"PA-30 governor and vacuum pump study pair")


if __name__ == "__main__":
    assembled = build_pair()
    bare_labels = ('F_6_3A_governor_body_study', 'governor_side_gear_cover', '211CC_vacuum_pump_body_study', 'vacuum_pump_rear_cover')
    bare = bd.Compound(children=[copy(part) for part in assembled.children if part.label in bare_labels])
    export_views("governor_vacuum_pump", {"assembled": assembled, "bare": bare, "exploded": build_pair(True)})
