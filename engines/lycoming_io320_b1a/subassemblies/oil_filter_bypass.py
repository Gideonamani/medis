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
    BRASS, CAST, RED, RUBBER, STEEL, compound, cylinder, export_views, hex_body, ring,
)


def build_oil_filter(cutaway=False):
    flange = bd.Polygon((-43,-28),(-31,-39),(31,-39),(50,-19),(53,18),
                        (38,34),(-29,36),(-46,18),align=None)
    adapter = bd.extrude(flange, amount=8)
    adapter = bd.fillet(adapter.edges().filter_by(bd.Axis.Z),3)
    core = bd.Pos(Z=7)*bd.Cone(31,35,16,align=(bd.Align.CENTER,bd.Align.CENTER,bd.Align.MIN))
    adapter += core + cylinder(72,22,3)
    adapter -= cylinder(23, -1, 27)
    for x in (-36, 36):
        for y in (-31, 31):
            adapter -= bd.Pos(x,y)*cylinder(7,-1,13)
    bypass_axis = bd.Pos(12, 16, 13)*bd.Rot(Y=90)
    adapter += bypass_axis * (cylinder(29,0,43) + cylinder(31,40,5))
    adapter -= bypass_axis * cylinder(16,20,27)
    can = ring(79,75,27,79) + cylinder(79,106,3)
    can += ring(81,75,27,3)
    can = bd.fillet(can.edges().filter_by_position(bd.Axis.Z,108.99,109.01), 1.4)
    wrench = hex_body(12,109,6) - cylinder(3,108,8)
    valve = cylinder(15,20,24) + hex_body(12,45,7)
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
    if cutaway:
        remove = bd.Pos(0, 69.4, 52) * bd.Box(145,140,145)
        strip = bd.Pos(0,-.3,52) * bd.Box(145,.6,145)
        parts[3:6] = [(n, p-remove, c) for n,p,c in parts[3:6]] + [
            ("canister_cut_face", can & strip, RED)
        ]
    return compound(parts, "Oil filter and thermostatic bypass study")


if __name__ == "__main__":
    export_views("oil_filter_bypass", {"assembled": build_oil_filter(), "cutaway": build_oil_filter(True)})
