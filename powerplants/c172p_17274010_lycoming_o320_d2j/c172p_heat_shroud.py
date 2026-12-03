"""0554006-1 carb-heat jacket on the No. 3 exhaust riser."""

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_INDUCTION as S
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_induction_datums as I
from powerplants.geometry import styled

SYSTEM_TAG = "exhaust"
EXPLODE_VECTOR = (0, 0, 72)


@memo
def _jacket():
    end = S["shroud_span"].value / 2
    diameter, wall = (S[key].value for key in ("shroud_od", "shroud_sheet"))
    pickup, _, pickup_od = I.shroud_outlet()
    # Swage the last few millimeters of the jacket in toward the exhaust tube.
    outer = C.revolve_x([(-end, 0), (-end, 33), (-end + 9, diameter / 2),
                         (end - 9, diameter / 2), (end, 33), (end, 0)])
    cavity = C.revolve_x([(-end - 1, 0), (-end - 1, 33 - wall),
                          (-end + 9, diameter / 2 - wall), (end - 9, diameter / 2 - wall),
                          (end + 1, 33 - wall), (end + 1, 0)])
    def pickup_profile(z, radius):
        return bd.Pos(pickup.X, pickup.Y, z) * bd.Circle(radius)

    collar = bd.loft([pickup_profile(21, 22), pickup_profile(41, 23),
                      pickup_profile(49, pickup_od / 2), pickup_profile(pickup.Z, pickup_od / 2)],
                     ruled=True)
    bore = bd.loft([pickup_profile(1, 22 - wall), pickup_profile(41, 23 - wall),
                    pickup_profile(49, pickup_od / 2 - wall),
                    pickup_profile(pickup.Z + 1, pickup_od / 2 - wall)], ruled=True)
    jacket = outer.fuse(collar).cut(cavity, bore)
    upper, lower = jacket.split(bd.Plane.XY, keep=bd.Keep.BOTH)
    return [
        styled(upper, "0554006-1_No3_upper_half_and_pickup", "#a3a7aa"),
        styled(lower, "0554006-1_No3_lower_half", "#858d93"),
    ]


@memo
def _clamps():
    rad = S["shroud_od"].value / 2
    end = S["shroud_span"].value / 2
    lower = _jacket()[1]

    def band_radius(x):
        return rad - max(0, abs(x) - (end - 9)) * (rad - 33) / 9 + .05

    parts = []
    for number, x in enumerate((-35, 35), start=1):
        stations = sorted((x - 4, (-1 if x < 0 else 1) * (end - 9), x + 4))
        inner = [(p, band_radius(p)) for p in stations]
        band = C.revolve_x([*inner, *((p, r + .8) for p, r in reversed(inner))])
        housing = bd.Pos(x, 0, -band_radius(x) - 1.6) * bd.Box(6, 10, 2.3)
        parts.append(styled(band.fuse(housing).cut(lower), f"AN737TW66_jacket_band_{number}",
                            Palette.MACHINED_STEEL))
    return parts


def build_shroud():
    return bd.Compound(label="Cessna 172P No. 3 carb-heat shroud",
                       children=[*_jacket(), *_clamps()])


@model
def c172p_no3_carb_heat_shroud():
    return build_shroud()


if __name__ == "__main__":
    c172p_no3_carb_heat_shroud()
