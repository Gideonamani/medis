"""74414 support with 72566 starter ring.

PC-303 Fig. 6 lists 74414 and 72566 under IO-320-B1A. PC-103 gives 149
teeth for the 12/14 pitch series. The study pitch diameter assumes the
12 DP member of the designation. Tooth flanks and hub dimensions are
illustrative. The supplier photograph informs the dark casting,
perimeter recesses and machined hub.
https://www.aircraftspruce.com.au/catalog/eppages/lycominggears_07-13322.php
The approximate pulley envelope follows Plane-Power 14-3001
p. 3's standard 7.5-inch support pulley reference.
https://www.lycoming.com/content/parts-catalog-io-aio-lio-aeio-320
https://www.aircraftspecialties.aero/ring-gear-12-14-pitch-72566/
https://ep.turbifycdn.com/ty/cdn/stylespilotshop/TAL12-70.pdf
"""

from copy import copy

import build123d as bd

from engines.lycoming_io320_b1a.subassemblies.accessory_housing_oil_pump import gear
from engines.lycoming_io320_b1a.subassemblies.fuel_distribution import (
    CAST, STEEL, compound, cylinder, export_views,
)

TEETH = 149
PITCH_RADIUS = TEETH * 25.4 / 24
ROOT_RADIUS = PITCH_RADIUS - 2.3
TIP_RADIUS = PITCH_RADIUS + 1.8


def section(points):
    return bd.revolve(bd.Plane.XZ * bd.Polygon(*points, align=None), axis=bd.Axis.Z)


def build_ring(exploded=False):
    # The photographed face rises steeply above the web. Put the belt
    # groove on the reverse side of the carrier, as in PC-303 Fig. 6.
    support = section([
        (31,-29), (59,-29), (59,-22), (95.25,-22), (95.25,-18),
        (86,-14), (86,-9), (95.25,-5), (95.25,0), (135,7), (150,10),
        (150,23), (148,25), (118,25), (112,26), (107,29), (101,36),
        (83,62), (79,66), (72,67), (31,67),
    ])
    hub_face = section([(31,67), (72,67), (72,68), (68,70), (31,70)])
    for angle in range(0, 360, 30):
        bolt_spot = bd.Rot(Z=angle) * bd.Pos(X=140)
        support -= bolt_spot * cylinder(9, 11, 16)
        support -= bolt_spot * cylinder(14, 22, 5)
    for angle in (20, 140, 260):
        location = bd.Rot(Z=angle) * bd.Pos(X=112)
        blister = cylinder(17, 24, 8)
        support += location * bd.fillet(
            blister.edges().filter_by_position(bd.Axis.Z, 31.99, 32.01), 3.2
        )
    for angle in range(0, 360, 60):
        location = bd.Rot(Z=angle) * bd.Pos(X=47.5)
        support -= location * cylinder(12.5, -31, 104)
        hub_face -= location * cylinder(12.5, 66, 6)
    ring = gear(TEETH, ROOT_RADIUS, TIP_RADIUS, 12) - cylinder(300, -1, 15)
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
