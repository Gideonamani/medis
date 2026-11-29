"""IO-320-B1A oil filter adapter and thermostatic bypass study.

Lycoming 9525 specifies oil filter and 53E22144 thermostatic bypass.
SI 1316 documents the bypass arrangement and 76510 gasket. Filter
canister and mounting envelope represent a generic spin-on installation.
The 77852 photo sets the separate cast bypass barrel and raised filter seat.
The exact filter variant and passages remain unresolved.
https://airplanepartsandservice.com/products/lycoming-77852-aircraft-oil-filter-base-assembly-cessna-beechcraft-piper
https://www.lycoming.com/engines/9525
https://device.report/m/16b84cf9d78671734fc2b62e06f41a1a9ac6123b4dd77c73f827025bc9ea235a
"""

import build123d as bd

from engines.lycoming_io320_b1a.subassemblies.fuel_distribution import (
    BRASS, RED, RUBBER, STEEL, compound, cylinder, export_views, hex_body, ring,
)


# A side-photo estimate measured relative to the mounting plane.
BARREL_DROP_DEG = 8
BYPASS_AXIS = bd.Pos(7, 13, 31) * bd.Rot(Y=90 + BARREL_DROP_DEG)
BARREL_LENGTH = 55
FILTER_DECK_Z = 45


def build_adapter():
    """Build the bare casting, then cut the visible seats and openings."""
    flange = bd.Polygon((-43,-29),(-34,-37),(12,-37),(24,-26),(24,24),
                        (12,35),(-33,35),(-45,28),align=None)
    flange = bd.fillet(flange.vertices(), 4)
    adapter = bd.extrude(flange, amount=8)
    core = bd.loft([
        bd.Pos(x, y, z) * bd.RectangleRounded(width, depth, radius)
        for x, y, z, width, depth, radius in (
            (-9, -1, 7, 62, 59, 14), (-10, 0, 18, 53, 51, 14),
            (-6, 1, 34, 56, 51, 14), (-2, 0, 42, 65, 57, 15),
        )
    ])
    # The root swells into the pedestal before the neck tapers toward the valve.
    barrel = bd.revolve(bd.Plane.XZ * bd.Polygon(
        (0,0), (15,0), (20,6), (20.5,12), (18,20),
        (15.5,33), (13.8,51), (13,55), (0,55), align=None,
    ), axis=bd.Axis.Z)
    barrel = BYPASS_AXIS * barrel
    # Blend under the seat and keep the casting clear of the seal plane.
    barrel &= bd.Pos(Z=-8) * bd.Box(220, 160, 50, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    adapter += core + cylinder(72, 41, 4) + barrel
    adapter -= BYPASS_AXIS * (cylinder(16, 23, 33) + cylinder(19, 53, 3))
    adapter -= cylinder(55, 42.8, 3)
    adapter += ring(26, 14, 42, 2.4)
    adapter -= cylinder(14, -1, 47)
    # The photo exposes two deck openings. The hidden galleries remain schematic.
    adapter -= bd.Pos(-13, 10, 35) * bd.extrude(bd.SlotOverall(23, 10), amount=9)
    adapter -= bd.Pos(12, -12) * cylinder(11, 35, 11)
    for x in (-34, 14):
        for y in (-27, 27):
            adapter -= bd.Pos(x, y) * cylinder(7, -1, 10)
    for x, y, w, d in ((-19,-14,31,19),(-16,14,37,20)):
        adapter -= bd.Pos(x,y,-1) * bd.extrude(bd.RectangleRounded(w,d,6), amount=7)
    return adapter


def build_oil_filter(cutaway=False):
    adapter = build_adapter()
    can = ring(79,75,27,79) + cylinder(79,106,3)
    can += ring(81,75,27,3)
    can = bd.fillet(can.edges().filter_by_position(bd.Axis.Z,108.99,109.01), 1.4)
    wrench = hex_body(12,109,6) - cylinder(3,108,8)
    valve = cylinder(15,25,BARREL_LENGTH-24) + hex_body(12,BARREL_LENGTH+1,7)
    parts = [
        ("77852_style_cast_adapter", adapter, "#404440"),
        ("canister_base", ring(77, 18, 25, 2), STEEL),
        ("filter_base_seal", ring(72, 64, 24.2, .8), RUBBER),
        ("spin_on_canister", can, "#e8e5da"),
        ("filter_media_study", ring(67, 36, 30, 75), "#b69a68"),
        ("perforated_center_tube_envelope", ring(34, 23, 27, 79), STEEL),
        ("53E22144_thermostatic_valve", BYPASS_AXIS*valve, BRASS),
        ("76510_valve_gasket", BYPASS_AXIS*ring(23,16,BARREL_LENGTH,1), RUBBER),
        ("canister_wrench_nut", wrench, STEEL),
    ]
    raised_filter_parts = {
        "canister_base", "filter_base_seal", "spin_on_canister", "filter_media_study",
        "perforated_center_tube_envelope", "canister_wrench_nut",
    }
    if cutaway:
        remove = bd.Pos(0, 69.4, 52) * bd.Box(145,140,145)
        strip = bd.Pos(0,-.3,52) * bd.Box(145,.6,145)
        parts[3:6] = [(n, p-remove, c) for n,p,c in parts[3:6]] + [
            ("canister_cut_face", can & strip, RED)
        ]
    parts = [(name, bd.Pos(Z=FILTER_DECK_Z-24.2)*shape if name in raised_filter_parts
              or name == "canister_cut_face" else shape, color) for name, shape, color in parts]
    return compound(parts, "Oil filter and thermostatic bypass study")


if __name__ == "__main__":
    assembled = build_oil_filter()
    bare = compound([("77852_style_cast_adapter", build_adapter(), "#404440")],
                    "77852 bare adapter study")
    export_views("oil_filter_bypass", {"assembled": assembled, "bare": bare,
                                      "cutaway": build_oil_filter(True)})
