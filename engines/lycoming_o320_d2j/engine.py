"""The O-320-D2J-specific engine geometry for the visual firewall-forward review."""
import build123d as bd
from cad import model

from core.castings import cyl_z, cyl_along, cyl_x
from core.materials import Palette
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.assemblies.pa30_routes import intake_endpoints
from engines.lycoming_o320_d2j.spec import D2J
from powerplants.geometry import styled, round_tube, sweep

CASE = "#50565d"
CARB_X = D2J["carb_x"].value
SUMP_FLANGE = D2J["sump_top_z"].value
SUMP_BOTTOM = D2J["sump_low_z"].value
CARB_INLET = SUMP_BOTTOM - D2J["carb_depth"].value
THROAT = D2J["throat_od"].value


def carb_inlet():
    return bd.Vector(CARB_X, 0, CARB_INLET), bd.Vector(0, 0, -1)


def _sump_tube_root(number):
    station = I.CYLINDERS[number]
    x = -259 if number < 3 else -451
    return bd.Vector(x, station.bank_sign * 172, -188)


def _section(z, length, width, center_x=-336):
    return bd.Pos(center_x, 0, z) * bd.RectangleRounded(length, width, min(20, width / 4))


def build_sump():
    # Four side collars lead from the lower plenum to the individual runner pieces.
    body = bd.loft((_section(SUMP_BOTTOM, 314, 235),
                    _section(SUMP_FLANGE - 14, 376, 300),
                    _section(SUMP_FLANGE - 4, 399, 316)), ruled=False)
    flange = bd.extrude(_section(SUMP_FLANGE - 6, 410, 323), amount=6)
    carb_pad = bd.extrude(_section(SUMP_BOTTOM, 108, 92, CARB_X), amount=7)
    body = body.fuse(flange, carb_pad)
    cuts = [bd.loft((_section(SUMP_BOTTOM + 7, 286, 208), _section(SUMP_FLANGE + 1, 384, 296))),
            cyl_z(SUMP_BOTTOM - 1, SUMP_BOTTOM + 9, THROAT, CARB_X)]
    for n in I.CYLINDERS:
        root = _sump_tube_root(n)
        side = I.CYLINDERS[n].bank_sign
        inside = root - bd.Vector(0, side * 36, 0)
        body = body.fuse(cyl_along(inside, root, 45))
        cuts.append(cyl_along(inside - bd.Vector(0, side * 8, 0), root + bd.Vector(0, side, 0), 36))
    return styled(body.cut(*cuts), "LW-10828_sump_study", CASE)


def _carb_plate(z, width, length):
    plate = bd.extrude(_section(z, length, width, CARB_X), amount=7)
    return plate.cut(*(cyl_z(z - 1, z + 8, 8.6, CARB_X + x, y)
                       for x in (-36, 36) for y in (-30, 30)))


def build_carburetor():
    # Open vertical air body, with a float chamber alongside it.
    low = _carb_plate(CARB_INLET, 89, 99)
    high = _carb_plate(SUMP_BOTTOM - 7, 91, 101)
    center = cyl_z(CARB_INLET + 5, SUMP_BOTTOM - 6, 75, CARB_X)
    venturi = bd.loft(tuple(bd.Pos(CARB_X, 0, z) * bd.Circle(radius)
                            for z, radius in ((CARB_INLET - 1, THROAT / 2),
                                              (CARB_INLET + 30, 23),
                                              (SUMP_BOTTOM + 1, THROAT / 2))))
    air = low.fuse(high, center).cut(venturi)
    bowl_lower = CARB_INLET + 11
    bowl = bd.loft((
        bd.Pos(CARB_X + 5, -45, bowl_lower) * bd.RectangleRounded(87, 50, 10),
        bd.Pos(CARB_X + 5, -45, bowl_lower + 48) * bd.RectangleRounded(96, 61, 10),
    )).cut(cyl_z(CARB_INLET, SUMP_BOTTOM, 75.1, CARB_X))
    ports = []
    for i, z in enumerate((CARB_INLET + 38, SUMP_BOTTOM - 20), 1):
        stem = cyl_along((CARB_X - 14, 37.5, z), (CARB_X - 14, 59, z), 9)
        tab = bd.Pos(CARB_X - 16, 58, z) * bd.Box(29, 4, 10)
        ports.append(styled(stem.fuse(tab), f"Carburetor_control_{i}", Palette.BRASS_FITTING))
    return [
        styled(air, "10-5217_updraft_air_body", Palette.MACHINED_ALUMINUM),
        styled(bowl, "10-5217_float_chamber", Palette.ALODINE_TAN),
        *ports,
    ]


def build_induction_runners():
    parts = []
    for n, station in I.CYLINDERS.items():
        root = _sump_tube_root(n) + bd.Vector(0, .15 * station.bank_sign, 0)
        _, (target, outward) = intake_endpoints(n)
        target += outward * .15
        path = bd.Edge.make_bezier(root, root + bd.Vector(0, 85 * station.bank_sign, 0),
                                   target + outward * 76, target)
        parts.append(sweep(f"D2J_induction_pipe_cyl_{n}", path, 39, 2, Palette.STAINLESS_TUBE))
    return parts


def ignition_pickup(number, upper):
    """Map the stock magneto-to-bank/level assignment from D2065 §11A-8."""
    bank = I.CYLINDERS[number].bank_sign
    magneto_side = -bank if upper else bank
    y, z, _ = I.MAGNETO_MOUNTS_YZC[0 if magneto_side > 0 else 1]
    return bd.Vector(I.X_ACCESSORY_BACK - 78.2, y + (8 if number < 3 else -8), z + (9 if upper else -9))


def build_accessory_envelopes():
    # Visual study envelopes for stock D2J magnetos and the 28 V charging package.
    mags = []
    for name, (y, z, _) in zip(("4251", "4250"), reversed(I.MAGNETO_MOUNTS_YZC), strict=True):
        face = I.X_ACCESSORY_BACK - 6
        mags.extend((
            styled(cyl_x(face - 12, face, 83, y, z), f"Slick_{name}_mount", Palette.MACHINED_ALUMINUM),
            styled(cyl_x(face - 55, face - 12, 78, y, z), f"Slick_{name}_frame", CASE),
            styled(cyl_x(face - 72, face - 55, 64, y, z), f"Slick_{name}_cover", Palette.FASTENER_BLACK),
        ))
    y, z = -137, -130
    gen = cyl_x(-91, -16, 101, y, z)
    vents = [bd.Pos(-61, y + iy, z + iz) * bd.Box(26, 10, 21)
             for iy in (-45, 45) for iz in (-19, 19)]
    gen = gen.cut(*vents)
    pulley = cyl_x(-17, -5, 57, y, z)
    plane = bd.Plane((-15, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    with bd.BuildSketch(plane) as belt_outer:
        bd.Circle(99)
        with bd.Locations((y, z)):
            bd.Circle(30.5)
        bd.make_hull()
    with bd.BuildSketch(plane) as belt_inner:
        bd.Circle(96)
        with bd.Locations((y, z)):
            bd.Circle(27.5)
        bd.make_hull()
    belt = bd.extrude(belt_outer.sketch - belt_inner.sketch, amount=4)
    return [*mags, styled(gen, "C172P_alternator_study", Palette.MACHINED_ALUMINUM),
            styled(pulley, "C172P_alternator_pulley", CASE),
            styled(belt, "C172P_alternator_belt_study", Palette.RUBBER_HOSE)]


def d2j_parts():
    return [build_sump(), *build_carburetor(), *build_induction_runners(), *build_accessory_envelopes()]


@model
def o320_d2j_delta():
    return bd.Compound(label="O-320-D2J variant geometry", children=d2j_parts())


if __name__ == "__main__":
    o320_d2j_delta()
