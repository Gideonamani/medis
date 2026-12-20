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

from copy import copy

import build123d as bd

from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.interfaces import STARTER_RING_TEETH as TEETH
from engines.lycoming_io320_b1a.subassemblies.accessory_housing_oil_pump import gear
from engines.lycoming_io320_b1a.subassemblies.fuel_distribution import (
    CAST, STEEL, compound, cylinder, export_views,
)

PITCH_RADIUS = TEETH * 25.4 / (2 * S.starter_pitch_dp)
ROOT_RADIUS = PITCH_RADIUS - 2.3
TIP_RADIUS = PITCH_RADIUS + 1.8


def section(points):
    return bd.revolve(bd.Plane.XZ * bd.Polygon(*points, align=None), axis=bd.Axis.Z)


def build_ring(exploded=False):
    # Revolved section with a rear bell cavity and a closed web under the hub.
    # Keep the front bolt land planar so bore-edge curves survive STEP round trips.
    support = section([
        (31,48), (59,48), (66,45), (80,9), (83,-9), (83,-22),
        (86,-25), (95.25,-25), (95.25,-21), (92,-19), (88,-15),
        (88,-10), (95,-7), (95,-3), (101,0), (136,5), (150,10),
        (150,23), (148,25.5), (121,25.5), (113,26), (107,29),
        (101,35), (96,44), (88,58), (83,63), (76,65), (31,65),
    ])
    hub_face = section([(31,65), (76,65), (75,67), (71,70), (31,70)])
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
        support -= location * cylinder(12.5, 46, 22)
        hub_face -= location * cylinder(12.5, 64, 8)
    ring = gear(TEETH, ROOT_RADIUS, TIP_RADIUS, 12, PITCH_RADIUS) - cylinder(300, -1, 15)
    # Turned edge breaks on the ring without altering tooth count.
    ring -= section([(155.5,0),(162,0),(162,1.15),(158.7,.8)])
    ring -= section([(155.5,12),(162,12),(162,10.85),(158.7,11.2)])
    ring = bd.Pos(Z=50 if exploded else 11) * ring
    return compound([("74414_dark_cast_support_and_pulley", support, "#424748"),
                     ("turned_hub_face", hub_face, "#b5b9ba"),
                     ("72566_ring_149_visual_teeth", ring, STEEL)], "74414 starter ring support")


if __name__ == "__main__":
    assembled = build_ring()
    bare_labels = ('74414_dark_cast_support_and_pulley', 'turned_hub_face')
    bare = bd.Compound(children=[copy(part) for part in assembled.children if part.label in bare_labels])
    export_views("starter_ring_gear", {"assembled": assembled, "bare": bare, "exploded": build_ring(True)})
