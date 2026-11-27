"""PA-30 governor and vacuum pump component pair.

Lycoming 9525 indicates rear governor and AN vacuum provision. Hartzell
Manual 130B lists F-6-3A for Twin Comanche PA-30, IO-320-B1A. RAPCO's
application chart includes 211CC for a PA-30 IO-320-B entry. Both are
reference variants. Serial-specific effectivity and mating interfaces are
unresolved. An identified F-6-3A core guides the external proportions. The 211CC
fittings follow one as-removed configuration.
https://baspartsales.com/f-6-3a-lycoming-io-320-b1a-hartzell-propeller-governor-assy-prop-struck-core/
https://baspartsales.com/211cc-rapco-airborne-dry-air-pump-assembly/
https://baspartsales.com/211cc-piper-airborne-dry-air-pump-assembly/
Shaft, flyweights, spool and vane rotor are schematic.
https://www.lycoming.com/engines/9525
https://www.scribd.com/document/634597683/Untitled
https://www.aircraftspruce.com/catalog/pdf/RapcoComplete.pdf
"""

import build123d as bd

from engines.lycoming_io320_b1a.subassemblies.fuel_distribution import (
    BRASS, RUBBER, STEEL, compound, cylinder, export_views, hex_body, radial, ring,
)


def base(side, opening, thickness):
    plate = bd.extrude(bd.RectangleRounded(side, side, 10), amount=thickness)
    for x in (-side*.34, side*.34):
        for y in (-side*.34, side*.34):
            plate -= bd.Pos(x,y)*cylinder(7,-1,thickness+2)
    return plate-cylinder(opening,-1,thickness+2)


CONTROL_AXIS = bd.Pos(21, 0, 20) * bd.Rot(Y=90)
VACUUM_PORTS = ((90, 15), (90, 40))
SEPARATION = 66


def turned(profile):
    return bd.revolve(bd.Plane.XZ * bd.Polygon(*profile, align=None), axis=bd.Axis.Z)


def governor_castings():
    # Stacked rounded housing stages and the narrow neck in the F-6-3A photo.
    housing = turned([
        (0,0),(23,0),(27,4),(30,9),(30,24),(27,28),(23,30),
        (23,39),(26,42),(30,46),(32,51),(32,62),(30,66),(0,66),
    ])
    housing += base(59, 22, 7)
    housing += CONTROL_AXIS * cylinder(29, 0, 15)
    housing += radial(cylinder(19, 19, 16), 105, 39)
    housing -= radial(cylinder(10, 26, 11), 105, 39)
    housing -= cylinder(22, -1, 12)
    housing -= cylinder(17, 10, 40)
    housing -= cylinder(34, 49, 18)
    housing -= CONTROL_AXIS * cylinder(12, 9, 7)
    cap = turned([(0,66),(29,66),(31,67),(31,71),(29,74),(0,74)])
    return housing, cap


def governor_parts(exploded):
    body, cap = governor_castings()
    lift = 18 if exploded else 0
    parts = [
        ("F_6_3A_governor_casting", body, "#3d4242"),
        ("governor_axial_cover", bd.Pos(Z=lift)*cap, "#444949"),
        ("governor_drive_shaft_study", cylinder(12,-20,69), STEEL),
        ("flyweight_carrier_study", ring(30, 12, 49, 5), STEEL),
        ("control_shaft", CONTROL_AXIS * cylinder(11.8, 9, 25+lift), STEEL),
        ("perforated_control_lever", CONTROL_AXIS * bd.Pos(Z=lift) *
         (ring(38, 12, 31, 3) - bd.Pos(X=13)*cylinder(5,30,5)
          - bd.Pos(X=-13)*cylinder(5,30,5)),
         "#aeb4b7"),
    ]
    for angle in range(0, 360, 90):
        location = bd.Rot(Z=angle) * bd.Pos(X=25)
        parts.append((f"governor_cover_bolt_{angle}", location * hex_body(3.5,74+lift,3), STEEL))
    spring_path = bd.Helix(2.4, 12, 10.5)
    spring_profile = bd.Plane(origin=spring_path @ 0,z_dir=spring_path % 0) * bd.Circle(.75)
    spring = CONTROL_AXIS * bd.Pos(Z=16) * bd.sweep(spring_profile,path=spring_path)
    parts.append(("external_return_spring", spring, STEEL))
    return parts


def vacuum_castings():
    # Square flange and concentric sidewall with separate cap.
    flange = base(60, 33, 7)
    body = flange + ring(61, 39, 7, 14) + ring(64, 50, 21, 28)
    body += ring(65, 50, 21, 2) + ring(65, 50, 45, 3)
    for angle, z in VACUUM_PORTS:
        body += radial(cylinder(18, 27, 10), angle, z)
        body -= radial(cylinder(10, 23, 15), angle, z)
    cap = cylinder(63, 49, 5)
    return body, cap


def vacuum_parts(exploded):
    body, cap = vacuum_castings()
    lift = 18 if exploded else 0
    drive = cylinder(11, -28, 69)
    for angle in range(0, 360, 30):
        drive += bd.Rot(Z=angle) * bd.Pos(5.4, 0, -21) * bd.Box(1.4, 1.05, 14)
    rotor = ring(35, 11, 23, 18)
    vanes = []
    for i, angle in enumerate(range(0,360,60),1):
        at = bd.Rot(Z=angle) * bd.Pos(18.5, 0, 32)
        rotor -= at * bd.Box(11, 3, 19)
        vanes.append((f"carbon_vane_{i}", at*bd.Box(10.8, 2.8, 18), RUBBER))
    straight = radial((hex_body(7,37,7) + cylinder(9,44,13)) - cylinder(5,36,22),
                      *VACUUM_PORTS[0])
    _, elbow_z = VACUUM_PORTS[1]
    path = bd.Spline((0,37,elbow_z), (0,47,elbow_z), (6,53,elbow_z),
                     (19,53,elbow_z), tangents=[(0,1,0),(1,0,0)])
    profile = bd.Plane(origin=path @ 0,z_dir=path % 0)
    elbow = bd.sweep(profile * (bd.Circle(5) - bd.Circle(3)),path=path)
    return [
        ("211CC_vacuum_pump_casting", body, "#343836"),
        ("vacuum_pump_rear_cover", bd.Pos(Z=lift)*cap, "#424746"),
        ("vacuum_splined_drive_study", drive, STEEL),
        ("drive_collar", ring(26, 11, -7, 11), STEEL),
        ("straight_vacuum_fitting_study", straight, "#567686"),
        ("elbow_vacuum_fitting_study", elbow, BRASS),
        ("rotor_envelope", rotor, "#535b5f"),
        *vanes,
    ]


def spaced_pair(governor, vacuum, label):
    parts = [(name, bd.Pos(X=x)*shape, color)
             for x, objects in ((-SEPARATION, governor), (SEPARATION, vacuum))
             for name, shape, color in objects]
    return compound(parts, label)


def build_pair(exploded=False):
    return spaced_pair(governor_parts(exploded), vacuum_parts(exploded),
                       "PA-30 governor and vacuum pump study pair")


def build_bare_pair():
    governor, governor_cap = governor_castings()
    pump, pump_cap = vacuum_castings()
    return spaced_pair(
        [("F_6_3A_governor_casting", governor, "#3d4242"),
         ("governor_axial_cover", governor_cap, "#444949")],
        [("211CC_vacuum_pump_casting", pump, "#343836"),
         ("vacuum_pump_rear_cover", pump_cap, "#424746")],
        "Bare governor and vacuum pump castings",
    )


if __name__ == "__main__":
    export_views("governor_vacuum_pump", {"bare": build_bare_pair(),
                                           "assembled": build_pair(),
                                           "exploded": build_pair(True)})
