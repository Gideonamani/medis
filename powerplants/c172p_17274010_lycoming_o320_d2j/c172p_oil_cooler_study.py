"""Trial C172P cooler elbows and full-radius hoses on the current D2J housing.

The paths are a fit study pending the installed clearance and support checks.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import cos, radians, sin

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from engines.lycoming_o320_d2j import ports as D2J_PORTS
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_ports as CP
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_baffles import oil_cooler_lower_tee
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_plumbing import _adel_clamp, _an8_nut, FIRESLEEVE_ORANGE, FITTING_BLUE
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_PLUMBING as PL
from powerplants.geometry import styled, sweep

# Former Issue 37 refinement-trial.json. Endpoints and handles are re-anchored
# to current 21A21533-05 and 8406R datums for each trial. mm and degrees.
# The 26 mm OD is the archived clearance sleeve, used in addition to current OD.
SCREEN_OD = 26.0
BEND_COMPARATOR = 117.3  # Eaton 303-8 research comparator, not an S2495 approval
_SLEEVE_ID = 10.4
_ADAPTER_LEG = 24.0
_ELBOW_LEG = 23.0
_COOLER_DIRECTION = bd.Vector(-1, 0, 0)
_CANDIDATES = (
    # Flow, -8 hose ID, engine clock, handle lengths and interior Bezier poles.
    ("Supply", "S2495-8-0272", -88.295, 172.72, 182.03, (
        (-678.1157, -260.3258, -231.0421), (-693.7412, -438.1327, -129.1445),
    )),
    ("Return", "S2495-8-0306", 70.0, 183.50, 236.18, (
        (-710.3492, -15.7467, 312.4195), (-794.1345, -181.5111, 304.1569),
        (-634.6964, -245.4319, 117.4476), (-696.6771, -209.4454, 106.2444),
    )),
)


# The installed routes: scripts/study_c172p_cooler_refit.py output (clock rad, standoff and handles mm, pole
# offsets mm) refitted with the engine elbow screened, and the supply again with the governor pad studs in the way
# (#65), and both again on the corrected housing casting (#584). scripts/check_c172p_oil_cooler_study.py --refit reports them.
INSTALLED_REFIT = (
    ("Supply", (-1.063834, 24.000000, 260.000000, 175.366407, 13.222501, -9.602670, -6.886060, -4.625193, -9.701538, -8.795786)),
    ("Return", (1.677739, 24.000000, 153.484942, 195.244299, -2.443623, -0.769775, 15.399478, 2.809059, 3.756582, 5.222488, 1.822882, 1.304571, 0.206067, 1.259201, 0.717654, -0.043180)),
)


@dataclass(frozen=True)
class CoolerRoute:
    flow: str
    part_number: str
    seat: bd.Vector
    engine_direction: bd.Vector
    standoff: float
    cooler_direction: bd.Vector
    curve: bd.Edge

    @property
    def corner(self) -> bd.Vector:
        return self.seat + _COOLER_DIRECTION * self.standoff

    def elbow(self) -> bd.Solid:
        """Seat an elbow envelope on the reconstructed land without assuming a drilled bore."""
        start = self.curve @ 0
        shoulder = C.cyl_along(self.seat, self.corner, 17.0)
        turn = bd.Solid.make_sphere(8.5, bd.Plane(self.corner))
        outlet = C.cyl_along(self.corner, start, 16.0)
        return styled(shoulder.fuse(turn, outlet), f"MS20823-8_{self.flow}_Engine_Elbow_Trial", FITTING_BLUE)

    def hose(self, diameter: float) -> bd.Solid:
        return sweep(f"{self.part_number}_{self.flow}_Trial", self.curve, diameter,
                     (diameter - _SLEEVE_ID) / 2.0, FIRESLEEVE_ORANGE)

    def hardware(self) -> list[bd.Solid]:
        diameter = PL["an8_firesleeve_od"].value
        middle, tangent = self.curve @ 0.5, self.curve % 0.5
        return [
            _an8_nut(f"AN818-8_{self.flow}_Engine_Nut_Trial", self.curve @ 0, self.engine_direction, diameter),
            _an8_nut(f"AN818-8_{self.flow}_Cooler_Nut_Trial", self.curve @ 1, self.cooler_direction, diameter),
            _adel_clamp(f"MS21919DG12_{self.flow}_Clamp_Station_Trial", middle, tangent, diameter),
        ]


@memo
def cooler_routes(refits: tuple[tuple[str, tuple[float, ...]], ...] = ()) -> tuple[CoolerRoute, ...]:
    """Build the candidate centerlines from current component interfaces."""
    routes = []
    by_flow = dict(refits)
    for flow, pn, clock_deg, inlet_handle, outlet_handle, interior in _CANDIDATES:
        standoff = _ADAPTER_LEG
        clock = radians(clock_deg)
        if flow in by_flow:
            clock, standoff, inlet_handle, outlet_handle, *offsets = by_flow[flow]
            changes = zip(offsets[0::3], offsets[1::3], offsets[2::3], strict=True)
            interior = tuple(tuple(bd.Vector(p) + bd.Vector(delta)) for p, delta in zip(interior, changes, strict=True))
        seat = bd.Vector(D2J_PORTS.oil_cooler_land(flow).frame.origin)
        axis = bd.Vector(0, -cos(clock), sin(clock))
        start = seat + _COOLER_DIRECTION * standoff + axis * _ELBOW_LEG
        # The cooler end is the 8406R's published hose port (c172p_ports.py): the fitting's branch along its +Z.
        direction = bd.Vector(*CP.cooler_port(flow).frame.z_axis)
        end = bd.Vector(*CP.cooler_hose_end(flow))
        curve = bd.Edge.make_bezier(start, start + inlet_handle * axis, *interior,
                                    end + outlet_handle * direction, end)
        routes.append(CoolerRoute(flow, pn, seat, axis, standoff, direction, curve))
    return tuple(routes)


@model
def c172p_oil_cooler_study() -> bd.Compound:
    """Current-housing and current-cooler hose candidates for fit and routing review."""
    diameter = PL["an8_firesleeve_od"].value
    hoses = [
        part for route in cooler_routes() for part in (route.elbow(), route.hose(diameter), *route.hardware())
    ]
    return bd.Compound(label="C172P_Oil_Cooler_Route_Study", children=[*hoses, *oil_cooler_lower_tee()])


if __name__ == "__main__":
    c172p_oil_cooler_study()
