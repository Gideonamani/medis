"""O-320-H2AD oil sump, carburettor and intake pipes (PC-122-H Figs. 12, 14 and 17)."""

from __future__ import annotations

import build123d as bd
from cad import model

from core import materials as M
from core.part_roles import with_role
from core.shared_parts import shared
from engines.lycoming_o320_h2ad import interfaces as I
from engines.lycoming_o320_h2ad.spec import S
from engines.lycoming_o320_h2ad.subassemblies import cylinder as Y
from families.lycoming_76_series import sump as K
from families.lycoming_parallel_valve import carburetor_ma4spa as MA
from families.lycoming_parallel_valve import cylinder_assembly as PV


def intake_port(cylinder: int) -> tuple[tuple[float, float, float], tuple[tuple[float, float], ...]]:
    """(centre of the lower face of the port's gasket, its two bolts from that centre in X and Y), engine frame."""
    where = Y.mount(cylinder)
    mouth = Y._port_path(0)[1]
    centre = where * bd.Pos(mouth[0], mouth[1] - PV.S.head_port_gasket_thickness, mouth[2])
    c = centre.position
    bolts = [(where * bd.Pos(bx, mouth[1], bz + Y.PORTS.position.Z)).position - c for bx, bz in Y.port_bolts(0)]
    return (c.X, c.Y, c.Z), tuple((b.X, b.Y) for b in bolts)


def runner(cylinder: int):
    return I.runner(cylinder, intake_port(cylinder)[0][:2])


def sump_values() -> tuple:
    """Everything the sump's shape depends on, as plain (name, value) pairs."""
    return (("sump_z", S.sump_flange_z), ("gasket", S.sump_gasket_thickness), ("outline", I.SUMP_OUTLINE_XY),
            ("bolts", (I.SUMP_LONG_BOLTS_XY, I.SUMP_CORNER_BOLTS_XY, I.SUMP_SHORT_BOLTS_XY)),
            ("bolt_lengths", (S.sump_long_bolt, S.sump_corner_bolt, S.sump_short_bolt)), ("oil_hole", I.SUMP_OIL_HOLE_XY),
            ("plenum_x", S.plenum_x), ("carb_z", I.CARB_PAD_Z), ("carb_studs", I.CARB_STUD_OFFSETS_XY), ("throat", S.carb_throat),
            ("runners", tuple((n, runner(n)[0]) for n in I.CYLINDERS)), ("spigot", I.RUNNER_SPIGOT), ("pipe_od", S.intake_pipe_od))


def _role(label: str) -> str:
    return "sump_gasket" if label.startswith("oil_sump_gasket") else "sump"


def build_sump() -> bd.Compound:
    parts = []
    for p in shared(K.sump_parts, sump_values()):
        parts += with_role([p], _role(p.label))
    return bd.Compound(label="oil_sump_LW14293", children=parts)


_CARBURETOR_FINISH = {"66224_Carburetor_gasket": "rubber_seal", "10-5217_updraft_air_body": "cast_aluminum", "10-5217_float_chamber": "alodine_tan",
                      "10-5217_bowl_drain_plug": "plated_bolt_steel"}


def build_carburetor() -> bd.Compound:
    parts = shared(MA.carburetor_parts, S.plenum_x, I.CARB_PAD_Z, S.carb_depth, S.carb_throat, I.CARB_STUD_OFFSETS_XY, (22.0, 30.0))
    parts = [M.style(p, p.label, _CARBURETOR_FINISH.get(p.label, "bearing_bronze")) for p in parts]  # the shared builder gives colours only
    nuts = shared(K.carburetor_nut_parts, S.plenum_x, I.CARB_PAD_Z - MA.GASKET_THICKNESS - MA.FLANGE_THICKNESS, I.CARB_STUD_OFFSETS_XY)
    return bd.Compound(label="carburetor_MA4SPA_10_5217", children=with_role([*parts, *nuts], "fuel_metering"))


def build_intake_pipe(cylinder: int) -> bd.Compound:
    port, bolts = intake_port(cylinder)
    _, end, way = runner(cylinder)
    parts = shared(K.intake_pipe_parts, port, end, way, (("bolts", bolts), ("pipe_od", S.intake_pipe_od), ("hose_od", S.intake_hose_od), ("bend", 66.0)))
    return bd.Compound(label=f"intake_pipe_{cylinder}", children=with_role(parts, "intake_pipes", f"cylinder {cylinder}"))


@model
def induction() -> bd.Compound:
    return bd.Compound(label="induction", children=[build_sump(), build_carburetor(), *(build_intake_pipe(n) for n in I.CYLINDERS)])


if __name__ == "__main__":
    print(induction().label)
