"""Photo-informed PA-30 charging-unit assemblies with illustrative internals."""

import argparse
from pathlib import Path

import build123d as bd
from OCP.BRepCheck import BRepCheck_Analyzer

from core.shape_ops import compound, cylinder, ring

ALUMINUM = "#a8b0b3"
BRASS = "#bd975a"
STEEL = "#63717b"
IRON = "#454a4b"
COPPER = "#ab603c"
INSULATOR = "#332e2a"
WINDING = "#824537"
SHAFT_D = 14


def hex_body(radius, z, depth):
    return bd.Pos(Z=z) * bd.extrude(bd.RegularPolygon(radius, 6), amount=depth)


def turned(points):
    return bd.revolve(bd.Plane.XZ * bd.Polygon(*points, align=None), axis=bd.Axis.Z)


def pulley(diameter):
    radius = diameter / 2
    return turned([(7,-24), (radius,-24), (radius,-21), (radius-7,-16),
                   (radius-7,-13), (radius,-8), (radius,-5), (7,-5)])


def ear(x, y, z, length=25):
    # The inner end bridges onto the housing and the outer end carries the bore.
    return bd.Pos(x, y, z) * bd.extrude(bd.SlotOverall(length, 18), amount=6)


def stud(name, x, y, z, diameter, color, insulator_color=INSULATOR):
    return [
        (name + "_insulator", bd.Pos(x,y) * ring(diameter+5, diameter,z,4), insulator_color),
        (name + "_stud", bd.Pos(x,y) * (cylinder(diameter,z,11)
          + hex_body(diameter*.85,z+6,3)), color),
    ]


def delco(high_output):
    """Two Delco layouts keyed to the photographed housings and parts drawings."""
    radius, length = (51,126) if high_output else (46,111)
    housing = ring(2*radius, 2*radius-7, 9, length-18)
    front = ring(2*radius+1, 29, 0, 9)
    rear = ring(2*radius+1, 27, length-9, 9)
    mount_x = radius + (8 if high_output else 7)
    front += ear(mount_x-6,0,1,31)
    front -= bd.Pos(mount_x,0) * cylinder(9,0,9)
    rear += ear(mount_x-6,0,length-7,31)
    rear -= bd.Pos(mount_x,0) * cylinder(9,length-9,11)
    if high_output:
        rear += bd.Pos(-radius+7,0) * ring(23,9,length,4)
    else:
        rear += bd.Pos(-radius+6,0) * ring(19,8,length,3)

    terminal_height = length - (28 if high_output else 27)
    terminal_placements = [
        bd.Pos(x,radius,terminal_height) * bd.Rot(X=-90) for x in (-14,14)
    ]
    for placement in terminal_placements:
        housing += placement * ring(13,5, -6,6)

    parts = [
        ("field_frame", housing, IRON),
        ("drive_end_frame", front, "#808685"),
        ("brush_end_frame", rear, "#626a69"),
        ("v_belt_pulley_study", pulley(76 if high_output else 68), IRON),
        ("armature_shaft", cylinder(SHAFT_D,-26,length+28), STEEL),
        ("armature_lamination_envelope", ring(radius+5,SHAFT_D,18,length-49), "#73797a"),
        ("copper_commutator", ring(28,SHAFT_D,length-26,13), COPPER),
        ("drive_bearing", ring(29,SHAFT_D,0,9), STEEL),
        ("brush_end_bearing", ring(27,SHAFT_D,length-9,9), STEEL),
    ]
    for angle in (90,270):
        at = bd.Rot(Z=angle) * bd.Pos(radius-12,0,length*.48)
        parts.append((f"field_coil_{angle}", at * bd.Box(11,25,length*.56), WINDING))
        brush = bd.Rot(Z=angle) * bd.Pos(18,0,length-19) * bd.Box(8,7,8)
        parts.append((f"brush_{angle}",brush,INSULATOR))
    # Both identified specimens carry the terminals on the field frame.
    for index, placement in enumerate(terminal_placements,1):
        insulator = ("#526653", "#9b5840")[index-1] if high_output else INSULATOR
        terminals = stud(f"barrel_terminal_{index}", 0, 0, 0, 5, BRASS, insulator)
        parts.extend((name, placement*shape, color) for name, shape, color in terminals)
    return parts


def fan(diameter):
    rotor = ring(38,SHAFT_D,-5,3)
    for angle in range(0,360,30):
        blade = bd.Rot(Z=angle) * bd.Pos(diameter*.32,0,-3.5) * bd.Rot(Z=-18) * bd.Box(
            diameter*.31, 5, 1.2
        )
        rotor += blade
    return rotor


def alternator(prestolite):
    """Open ALX shell or InterAv end frame with exposed rectifier plates."""
    radius, rear_z = (61,76) if prestolite else (53,64)
    end = 18 if prestolite else 15
    stator_end = rear_z - 20
    front = ring(radius*2,31,0,end)
    if prestolite:
        front += ear(radius+3,0,0,33)
        front += bd.Rot(Z=180) * ear(radius-3,0,1,26)
        front -= bd.Pos(radius+8,0) * cylinder(10,-1,9)
        front -= bd.Pos(-radius-5,0) * cylinder(8,-1,9)
    else:
        # The broad offset front plate has two unequal mounting extensions.
        plate = bd.Polygon((-64,-38),(-44,-51),(40,-51),(68,-25),
                           (61,20),(25,52),(-40,53),(-64,35), align=None)
        front += bd.extrude(bd.fillet(plate.vertices(),6), amount=7) - cylinder(31,-1,9)
        for x,y in ((-54,-27),(-55,20),(53,-24)):
            front -= bd.Pos(x,y)*cylinder(9,-1,10)
    back = ring(radius*2,30,stator_end,rear_z-stator_end)
    if prestolite:
        back += ear(radius+3,0,rear_z-8,33)
        back -= bd.Pos(radius+8,0) * cylinder(10,rear_z-9,10)
    for angle in range(0,360,30):
        location = bd.Rot(Z=angle)*bd.Pos(X=radius-16)
        front -= location * bd.extrude(bd.SlotOverall(20,7,rotation=12),amount=end+1)
        back -= bd.Pos(Z=stator_end) * location * bd.extrude(bd.SlotOverall(19,6),amount=22)

    stator = ring(radius*2-4,radius*1.38,end,stator_end-end)
    parts = [
        ("drive_end_casting",front,ALUMINUM),
        ("rear_end_casting",back,ALUMINUM),
        ("stator_band",stator,"#8d4239" if prestolite else "#96968c"),
        ("external_cooling_fan",fan(radius*1.75),IRON),
        ("v_belt_pulley_study",pulley(69 if prestolite else 65),IRON),
        ("rotor_shaft",cylinder(SHAFT_D,-26,rear_z+25),STEEL),
        ("claw_pole_rotor_envelope",ring(radius*1.17,SHAFT_D,end+4,stator_end-end-8),STEEL),
        ("drive_bearing",ring(31,SHAFT_D,0,10),STEEL),
        ("rear_bearing",ring(30,SHAFT_D,rear_z-10,10),STEEL),
    ]
    for angle in range(15,360,30):
        coil = bd.Rot(Z=angle) * bd.Pos(radius*.637,0,end+3) * cylinder(4.2,0,stator_end-end-6)
        parts.append((f"stator_end_turn_{angle}",coil,COPPER))
    if prestolite:
        parts.append(("rear_brush_holder",bd.Pos(32,-15,rear_z+4)*bd.Box(24,19,8),INSULATOR))
        parts.extend(stud("output", -25,19,rear_z,6,BRASS))
        parts.extend(stud("field", 27,18,rear_z,4,ALUMINUM))
    else:
        # The exact-part rear photograph shows separate rectifier carrier sectors.
        for index,angle in enumerate((0,120,240),1):
            carrier = bd.Rot(Z=angle) * bd.Pos(radius-16,0,rear_z+2) * bd.Box(18,29,4)
            parts.append((f"rectifier_carrier_{index}",carrier, "#a63d2e" if index==1 else "#a66143"))
            for side in (-1,1):
                diode = bd.Rot(Z=angle) * bd.Pos(radius-16,side*8) * cylinder(8,rear_z+4,3)
                parts.append((f"rectifier_{index}_{side}",diode,STEEL))
        parts.extend(stud("output", 9,35,rear_z,6,BRASS))
        parts.extend(stud("field",18,-31,rear_z,4,ALUMINUM))
    return parts


VARIANTS = {
    "1101900": ("Delco-Remy 1101900 generator", delco, False),
    "1101915": ("Delco-Remy 1101915 generator", delco, True),
    "alx-8403": ("Prestolite ALX-8403 alternator", alternator, True),
    "015-01237": ("InterAv A-152A alternator", alternator, False),
}


def build_variant(variant, cutaway=False):
    label, build, option = VARIANTS[variant]
    parts = build(option)
    if cutaway:
        section = bd.Pos(Y=94) * bd.Box(230,188,330)
        parts = [
            (f"{name}_{index}", fragment, color)
            for name, solid, color in parts
            for index, fragment in enumerate((solid - section).solids(), 1)
        ]
    return compound(parts, label)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", choices=VARIANTS)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for view in ("assembled","cutaway"):
        model = build_variant(args.variant, cutaway=(view=="cutaway"))
        solids = model.solids()
        if not solids or any(s.volume<=0 or not s.is_valid for s in solids):
            raise ValueError(f"Invalid solids in {view}")
        path = args.output/f"{args.variant}_{view}"
        bd.export_gltf(model,path.with_suffix(".glb"),binary=True,linear_deflection=.16)
        if view == "assembled":
            bd.export_step(model,path.with_suffix(".step"))
            restored = bd.import_step(path.with_suffix(".step")).solids()
            if len(restored)!=len(solids) or any(not s.is_valid or s.volume<=0 for s in restored):
                raise ValueError("STEP changed the solid count or validity")
            flags = [i for i,s in enumerate(restored,1)
                     if not BRepCheck_Analyzer(s.wrapped,True,False,True).IsValid()]
            print(f"{args.variant} reopened STEP {len(restored)} solids, exact-curve flags {flags}",flush=True)
        print(f"{args.variant} {view} {len(solids)} solids",flush=True)


if __name__ == "__main__":
    main()
