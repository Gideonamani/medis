"""74414 support with 72566 starter ring.

PC-303 Fig. 6 lists 74414 and 72566 under IO-320-B1A. PC-103 gives 149
teeth for the 12/14 pitch series. The study pitch diameter assumes the
12 DP member of the designation. Tooth flanks and hub dimensions are
illustrative. The marked auction example shows the reverse cavity, belt groove, and
scalloped outer machined land. Repair history and dimensions are unverified.
https://www.proxibid.com/lotinformation/98691134/lycoming-starter-ring-gear-74414-repaired
https://www.aircraftspruce.com.au/catalog/eppages/lycominggears_07-13322.php
The approximate pulley envelope follows Plane-Power 14-3001
p. 3's standard 7.5-inch support pulley reference.
https://www.lycoming.com/content/parts-catalog-io-aio-lio-aeio-320
https://www.aircraftspecialties.aero/ring-gear-12-14-pitch-72566/
https://ep.turbifycdn.com/ty/cdn/stylespilotshop/TAL12-70.pdf
"""

import build123d as bd

from families.lycoming_parallel_valve.reference_spec import R as S
from families.lycoming_parallel_valve.reference_interfaces import STARTER_RING_TEETH as TEETH
from families.lycoming_parallel_valve.shapes import STEEL, compound, cylinder, gear

PITCH_RADIUS = TEETH * 25.4 / (2 * S.starter_pitch_dp)
ROOT_RADIUS = PITCH_RADIUS - 2.3
TIP_RADIUS = PITCH_RADIUS + 1.8


def section(points):
    return bd.revolve(bd.Plane.XZ * bd.Polygon(*points, align=None), axis=bd.Axis.Z)


def build_ring(exploded=False):
    # The web on the crank flange is 7 mm thick, Z 54 to 61, and the teeth stand 44 mm behind its front face
    # (research/front_end_stations.md).
    # Revolved section with a rear bell cavity and a closed web under the hub.
    # Keep the front bolt land planar so bore-edge curves survive STEP round trips.
    support = section([
        (31,54), (62,54), (69,50), (80,12), (83,-9), (83,-22),
        (86,-25), (95.25,-25), (95.25,-21), (92,-19), (88,-15),
        (88,-10), (95,-7), (95,-3), (101,0), (136,5), (150,10),
        (150,23), (148,25.5), (121,25.5), (113,26), (107,29),
        (101,35), (97,43), (91,52), (86,57), (79,59), (31,59),
    ])
    hub_face = section([(31,59), (79,59), (78,60), (75,61), (31,61)])
    bolt_angles = range(0, 360, 30)
    # Relief below the turned land, with uncut pads around the mounting holes.
    relief = cylinder(273, 23.6, 4) - cylinder(218, 23, 6)
    for angle in bolt_angles:
        bolt_spot = bd.Rot(Z=angle) * bd.Pos(X=139)
        relief -= bolt_spot * cylinder(24, 23, 6)
    support -= relief
    for angle in bolt_angles:
        bolt_spot = bd.Rot(Z=angle) * bd.Pos(X=139)
        support -= bolt_spot * cylinder(8.5, 0, 28)
    for angle in range(0, 360, 60):
        location = bd.Rot(Z=angle) * bd.Pos(X=52.5)
        support -= location * cylinder(12.5, 52, 10)
        hub_face -= location * cylinder(12.5, 58, 5)
    ring = gear(TEETH, ROOT_RADIUS, TIP_RADIUS, 12, PITCH_RADIUS) - cylinder(300, -1, 15)
    # Turned edge breaks on the ring without altering tooth count.
    ring -= section([(155.5,0),(162,0),(162,1.15),(158.7,.8)])
    ring -= section([(155.5,12),(162,12),(162,10.85),(158.7,11.2)])
    ring = bd.Pos(Z=50 if exploded else 11) * ring
    return compound([("74414_dark_cast_support_and_pulley", support, "#424748"),
                     ("turned_hub_face", hub_face, "#b5b9ba"),
                     ("72566_ring_149_visual_teeth", ring, STEEL)], "74414 starter ring support")

