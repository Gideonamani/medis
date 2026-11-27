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

from copy import copy

import build123d as bd

from engines.lycoming_io320_b1a.subassemblies.fuel_distribution import (
    BRASS, CAST, RED, RUBBER, STEEL, compound, cylinder, export_views, hex_body, ring,
)


def build_oil_filter(cutaway=False):
    flange = bd.Polygon((-43,-28),(-31,-39),(31,-39),(50,-19),(53,18),
                        (38,34),(-29,36),(-46,18),align=None)
    adapter = bd.extrude(flange, amount=8)
    adapter = bd.fillet(adapter.edges().filter_by(bd.Axis.Z),3)
    core = bd.loft([
        bd.Pos(x, y, z) * bd.RectangleRounded(width, depth, radius)
        for x, y, z, width, depth, radius in (
            (-3, -4, 7, 74, 57, 13), (-7, -3, 17, 63, 52, 13),
            (-8, -1, 36, 58, 50, 11), (-1, 0, 43, 68, 56, 14),
        )
    ], ruled=True)
    adapter += core + cylinder(72,42,3)
    adapter -= cylinder(23, -1, 48)
    for x in (-36, 36):
        for y in (-31, 31):
            adapter -= bd.Pos(x,y)*cylinder(7,-1,13)
    bypass_axis = bd.Pos(12, 13, 21)*bd.Rot(Y=90)
    barrel = bd.revolve(bd.Plane.XZ * bd.Polygon(
        (0,0), (17,0), (20,5), (19,11), (16,16),
        (14,30), (13.5,40), (12.8,45), (0,45), align=None,
    ), axis=bd.Axis.Z)
    barrel = bd.fillet(barrel.edges().filter_by(bd.GeomType.CIRCLE).filter_by_position(
        bd.Axis.Z, 4.99, 5.01), 1.8)
    adapter += bypass_axis * barrel
    adapter -= bypass_axis * cylinder(16,20,27)
    can = ring(79,75,27,79) + cylinder(79,106,3)
    can += ring(81,75,27,3)
    can = bd.fillet(can.edges().filter_by_position(bd.Axis.Z,108.99,109.01), 1.4)
    wrench = hex_body(12,109,6) - cylinder(3,108,8)
    valve = cylinder(15,20,25) + hex_body(12,45,7)
    parts = [
        ("77852_style_cast_adapter", adapter, "#404440"),
        ("canister_base", ring(77, 18, 25, 2), STEEL),
        ("filter_base_seal", ring(72, 64, 24.2, .8), RUBBER),
        ("spin_on_canister", can, "#e8e5da"),
        ("filter_media_study", ring(67, 36, 30, 75), "#b69a68"),
        ("perforated_center_tube_envelope", ring(34, 23, 27, 81), STEEL),
        ("53E22144_thermostatic_valve", bypass_axis*valve, BRASS),
        ("76510_valve_gasket", bypass_axis*ring(24,16,44,1), RUBBER),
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
    parts = [(name, bd.Pos(Z=20)*shape if name in raised_filter_parts
              or name == "canister_cut_face" else shape, color) for name, shape, color in parts]
    return compound(parts, "Oil filter and thermostatic bypass study")


if __name__ == "__main__":
    assembled = build_oil_filter()
    bare_labels = ('77852_style_cast_adapter',)
    bare = bd.Compound(children=[copy(part) for part in assembled.children if part.label in bare_labels])
    export_views("oil_filter_bypass", {"assembled": assembled, "bare": bare, "cutaway": build_oil_filter(True)})
