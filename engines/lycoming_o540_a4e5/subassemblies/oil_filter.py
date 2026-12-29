"""Lycoming O-540-A4E5: the oil filter on its base with the bypass valve, and the oil and breather fittings of the accessory housing
(PC-515-A4E5 Fig. 18). The elbow at the oil cooler's boss is part of the housing (`accessory_housing._elbow`). See dossier 16."""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from accessories.champion_oil_filter import geometry as champion
from core import castings as C, materials as M
from core.part_roles import with_role
from engines.lycoming_o540_a4e5.subassemblies import accessory_housing as AH
from families.lycoming_parallel_valve import hardware as HW
from families.lycoming_parallel_valve.wide_deck import housing_stations_six as H, oil_filter

FILTER = "CH48110-1"      # documented: Lycoming's LW-13215 (accessories/champion_oil_filter)
AFT = AH.AFT


def _fittings() -> list[tuple[bd.Shape, str, str]]:
    """Plug 62417 with its gasket, the cooler hose's nipple AN816-8, and the breather's bushing AN912-7D. Threads are drawn plain."""
    plug, nipple, breather = AH.K.point((*H.BYPASS_YZ, H.BYPASS_DEPTH)), AH.K.point((*H.COOLER_RETURN_YZ, H.COOLER_RETURN_DEPTH)), AH.K.point((*H.BREATHER_YZ, H.BREATHER_DEPTH))
    gasket = HW.ring_solid(20.5, 15.95, 1.5).moved(bd.Location((0, 0, 0.02)))                 # 5/8 in inside: documented
    body = HW.hex_solid(19.0, 1.54, 8.0) + HW.cyl(15.88, -12.0, 14.0)
    pipe = HW.cyl(12.7, -11.0, 12.0) + HW.hex_solid(20.6, 0.5, 8.0) + HW.cyl(19.05, 8.0, 14.0) + bd.Solid.make_cone(9.525, 6.8, 6.5, bd.Plane((0, 0, 21.9))) - HW.cyl(9.9, -12.0, 50.0)
    bushing = HW.cyl(20.9, -12.0, 13.5) + HW.hex_solid(25.4, 0.5, 7.0) - HW.cyl(17.2, -13.0, 30.0)
    return [(HW.place(HW.one_solid(s), at, AFT), label, finish) for s, at, label, finish in (
        (gasket, plug, "06E19769-0.63_Gasket_Bypass_Plug", "bearing_bronze"), (body, plug, "62417_Oil_Cooler_Bypass_Plug", "plated_bolt_steel"),
        (pipe, nipple, "AN816-8_Nipple", "machined_aluminum"), (bushing, breather, "AN912-7D_Breather_Bushing", "machined_aluminum"))]


def _breather_elbow() -> bd.Shape:
    """AN844-10D, a 45 degree elbow for a 5/8 in hose, turned up and to port, clear of the oil cooler's hose."""
    seat = AH.K.point((*H.BREATHER_YZ, H.BREATHER_DEPTH + 7.5))
    bend, way = seat + bd.Vector(-13.0, 0.0, 0.0), bd.Vector(-1.0, 0.35, 0.94).normalized()
    end = bend + way * 42.0
    body = C.cyl_along(seat + bd.Vector(14.0, 0, 0), seat, 17.1).fuse(C.cyl_along(seat - bd.Vector(0.02, 0, 0), bend, 19.0), bd.Solid.make_sphere(9.5, bd.Plane(bend)), C.cyl_along(bend, end, 15.9),
                                                                     C.cyl_along(end - way * 6.0, end - way * 3.0, 17.2))
    body = body.cut(C.cyl_along(seat + bd.Vector(15.0, 0, 0), bend, 12.6), bd.Solid.make_sphere(6.3, bd.Plane(bend)), C.cyl_along(bend, end + way, 12.6))
    return M.style(HW.one_solid(body), "AN844-10D_Breather_Elbow", "machined_aluminum")


@memo
def oil_filter_parts() -> list[bd.Shape]:
    plug_and_nipple, bushing = [M.style(*f) for f in _fittings()[:3]], M.style(*_fittings()[3])
    return [*oil_filter.oil_filter_parts(AH.FACE_X, H, champion.build_filter_parts(FILTER)), *with_role(plug_and_nipple, "accessory_housing"), *with_role([bushing, _breather_elbow()], "breather")]


@model
def oil_filter_assembly() -> bd.Compound:
    return bd.Compound(label="O-540-A4E5 oil filter, bypass valve and breather", children=oil_filter_parts())


if __name__ == "__main__":
    oil_filter_assembly()
