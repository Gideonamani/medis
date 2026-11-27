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

import build123d as bd

from engines.lycoming_io320_b1a.subassemblies.fuel_distribution import (
    BRASS, CAST, RUBBER, STEEL, compound, cylinder, export_views, radial, ring,
)


def base(side, opening, thickness):
    plate = bd.extrude(bd.RectangleRounded(side, side, 10), amount=thickness)
    for x in (-side*.34, side*.34):
        for y in (-side*.34, side*.34):
            plate -= bd.Pos(x,y)*cylinder(7,-1,thickness+2)
    return plate-cylinder(opening,-1,thickness+2)


def build_pair(exploded=False):
    governor = base(74, 23, 8) + ring(53, 36, 8, 45) + ring(65, 36, 52, 15)
    governor += bd.Pos(-14,0,22)*bd.extrude(bd.RectangleRounded(57,44,10),amount=36)
    governor -= cylinder(36,18,52)
    control_tower = bd.Pos(X=13)*ring(32,16,64,16)
    governor += control_tower
    for y in (-12,12):
        governor += bd.Pos(-25,y,50)*cylinder(14,0,11)
    cap_z = 112 if exploded else 80
    governor_parts = [
        ("F_6_3A_governor_body_study", governor, "#404341"),
        ("governor_pilot_valve_and_drive_shaft", cylinder(12, -16, 95), STEEL),
        ("flyweight_carrier", cylinder(31, 60, 6), STEEL),
        ("governor_top_cover", cylinder(64, cap_z, 5), CAST),
        ("governor_side_gear_cover", radial(cylinder(39,34,5),180,35), CAST),
        ("control_lever_hub", bd.Pos(X=13)*cylinder(25,cap_z+5,6), STEEL),
        ("external_speed_setting_lever", bd.Pos(12, 0, cap_z+9) *
         bd.extrude(bd.SlotOverall(64,12),amount=5), STEEL),
    ]
    for x in (-12,12):
        governor_parts.append((f"flyweight_{x}", bd.Pos(x,0,71)*bd.Box(8,9,10), STEEL))

    pump = base(71, 21, 7) + ring(69, 56, 7, 42)
    pump += ring(73, 56, 9, 3) + ring(72, 56, 45, 3)
    for angle in range(0,360,90):
        at = bd.Rot(Z=angle)*bd.Pos(X=28)
        pump += at*cylinder(10,44,5)
    for angle, z in ((85,35),(95,17)):
        boss = radial(ring(24,11,33,13),angle,z)
        pump += boss
        pump -= radial(cylinder(11,26,21),angle,z)
    shaft = cylinder(13,-13,57)
    rotor = cylinder(36,14,29) - cylinder(13,13,31)
    vanes = []
    for i, angle in enumerate(range(0,360,60),1):
        blade = bd.Rot(Z=angle)*bd.Pos(21,0,28.5)*bd.Box(13,3.2,29)
        rotor -= bd.Rot(Z=angle)*bd.Pos(21,0,28.5)*bd.Box(13.4,3.5,30)
        vanes.append((f"carbon_vane_{i}",blade,RUBBER))
    pump_parts = [
        ("211CC_vacuum_pump_body_study",pump,"#303431"),
        ("vacuum_drive_shaft",shaft,STEEL),
        ("eccentric_rotor_study",rotor,STEEL),
        ("vacuum_pump_rear_cover",cylinder(72,73 if exploded else 49,5),"#454744"),
        ("breakaway_drive_coupling_study",ring(25,13,-11,10),BRASS),
        *vanes,
    ]
    parts = [(n,bd.Pos(X=-65)*s,c) for n,s,c in governor_parts]
    parts += [(n,bd.Pos(X=65)*s,c) for n,s,c in pump_parts]
    return compound(parts,"PA-30 governor and vacuum pump study pair")


if __name__ == "__main__":
    export_views("governor_vacuum_pump", {"assembled": build_pair(), "exploded": build_pair(True)})
