"""The engine-driven fuel pump `LW-15472` on a wide-deck engine: where it stands on the housing's pad, and how the eccentric on the left
idler's hub works its plunger `61544`. The four's sources are in `engines/lycoming_o320_e2d/subassemblies/fuel_pump.py`.

The pump is an accessory, so its module is passed in (`pump`).
"""

from __future__ import annotations

from dataclasses import dataclass
from math import atan2, cos, degrees, hypot, radians, sin, sqrt
from types import ModuleType

import build123d as bd

from core.materials import Palette
from core.part_roles import with_role
from core.shape_ops import styled
from families.lycoming_parallel_valve.wide_deck import housing_stations as H

ECC_POINTS = 240.0               # where the eccentric's throw points at 0 degrees of crank, from +Y: illustrative

# The accessory's part names, as the engine names them: the system and explode rules key on these prefixes.
# The accessory's "link" is the pump's inner lever; the audit reads any part named "link" as a support bracket.
_RENAME = (("60096_gasket", "60096_Fuel_pump_gasket"), ("STD-33_washer_", "STD-33_Fuel_pump_washer_"),
           ("STD-1882_screw_", "STD-1882_Fuel_pump_screw_"), ("link", "LW-15472_Fuel_pump_inner_lever"))


def _engine_name(name: str) -> str:
    for old, new in _RENAME:
        if name == old or (name.startswith(old) and old.endswith("_")):
            return new + name[len(old):]
    return f"LW-15472_Fuel_pump_{name}"


def guide_slant_deg() -> float:
    """How far the plunger's guide leans from upright, its top toward the engine's middle."""
    (y1, z1), (y0, z0) = H.FUEL_PUMP_GUIDE
    return degrees(atan2(y0 - y1, z1 - z0))


def guide_miss(yz: tuple[float, float]) -> float:
    """How far the guide's line passes from an engine (Y, Z)."""
    (y1, z1), (y0, z0) = H.FUEL_PUMP_GUIDE
    return abs((yz[0] - y0) * (z1 - z0) - (yz[1] - z0) * (y1 - y0)) / hypot(y1 - y0, z1 - z0)


@dataclass(frozen=True)
class FuelPump:
    """The pump on one engine: the X of its housing's joint face, the middle of its left idler, and how far that turns for a turn of the crankshaft."""

    pump: ModuleType
    face_x: float
    idler_yz: tuple[float, float]
    turn: float

    @property
    def pad_face_x(self) -> float:
        return self.face_x - H.FUEL_PUMP_DEPTH

    def location(self) -> bd.Location:
        """The accessory's frame on the pad: its mounting face 0.8 mm (the gasket) aft of the pad face, leaning with it."""
        return bd.Location((self.pad_face_x - self.pump.dim("gasket_thickness"), *H.FUEL_PUMP_YZ), (H.FUEL_PUMP_TILT_DEG, 0, 0))

    def in_pump_frame(self, yz: tuple[float, float]) -> tuple[float, float]:
        """An engine (Y, Z) as the pump's own (Y, Z)."""
        a, (y, z) = radians(H.FUEL_PUMP_TILT_DEG), H.FUEL_PUMP_YZ
        dy, dz = yz[0] - y, yz[1] - z
        return dy * cos(a) + dz * sin(a), dz * cos(a) - dy * sin(a)

    def eccentric_center_yz(self, crank_deg: float) -> tuple[float, float]:
        a = radians(ECC_POINTS + self.turn * crank_deg)
        return self.idler_yz[0] + self.pump.ECC_E * cos(a), self.idler_yz[1] + self.pump.ECC_E * sin(a)

    def plunger_x(self) -> float:
        return self.pad_face_x - self.pump.dim("gasket_thickness") + self.pump.CREST_X

    def plunger_top(self, crank_deg: float) -> float:
        """Where the plunger's flat top meets the eccentric, up its line from the idler's middle: the eccentric's lowest point
        over the top's width."""
        (ey, ez), (iy, iz), a = self.eccentric_center_yz(crank_deg), self.idler_yz, radians(guide_slant_deg())
        along = (ez - iz) * cos(a) - (ey - iy) * sin(a)
        across = (ez - iz) * sin(a) + (ey - iy) * cos(a)
        return along - sqrt(self.pump.ECC_R ** 2 - max(0.0, abs(across) - self.pump.PLUNGER_R) ** 2)

    def plunger_stroke(self, crank_deg: float) -> float:
        """How far below its highest the eccentric holds the plunger at `crank_deg`."""
        return max(self.plunger_top(a / 2) for a in range(0, 1440)) - self.plunger_top(crank_deg)

    def plunger(self, crank_deg: float) -> list[bd.Solid]:
        """61544 plunger in its guide, under the eccentric, head down on the pump arm."""
        solid = self.pump.plunger(self.plunger_stroke(crank_deg)).moved(self.location())
        # It slides in the housing and stays there when the pump leaves.
        return with_role([styled(solid, "61544_Fuel_pump_plunger", Palette.MACHINED_STEEL)], "accessory_housing")

    def parts(self, crank_deg: float) -> list[bd.Solid]:
        """The whole LW-15472 (internals included), its gasket, washers and screws, on the pad, arm on the plunger."""
        at, parts = self.location(), []
        for name, shape, colour in self.pump.build_parts(drive=False, stroke=self.plunger_stroke(crank_deg)):
            solid = shape.moved(at)
            solid.label, solid.color = _engine_name(name), bd.Color(colour)
            parts.append(solid)
        return with_role(parts, "fuel_pump")
