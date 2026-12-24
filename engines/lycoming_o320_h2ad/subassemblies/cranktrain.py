"""O-320-H2AD crankshaft, rods and pistons, camshaft and pump gear (PC-122-H Figs. 4, 5, 7 and 15).

The crankshaft 13B47026 has the shapes of the parallel-valve forging (same throws, pins and cheeks, 60294-9 Fig. 7-3) at
this engine's own stations, and a flat rear end that the 76 series gear bolts to. The rods are the D2J's part number.
"""

from __future__ import annotations

from types import SimpleNamespace

import build123d as bd
from cad import model

from core.part_motion import with_motion
from core.part_roles import with_role
from core.shared_parts import shared
from engines.lycoming_o320_h2ad import interfaces as I
from engines.lycoming_o320_h2ad.spec import S
from families.lycoming_76_series import camshaft
from families.lycoming_76_series.crank_gear import rear_end_holes, rear_gear_parts
from families.lycoming_parallel_valve.cranktrain import crankshaft as forging
from families.lycoming_parallel_valve.cranktrain.piston_rod import build_piston_rod_at_cylinder

ENGINE = SimpleNamespace(interfaces=I, spec=S)  # what the family builders read


def _body_values() -> forging.BodyValues:
    """The forging's stations for this engine, under the names the shared builder reads."""
    stations = SimpleNamespace(
        X_FRONT_MAIN_END=I.X_FRONT_MAIN_END, X_OIL_SLINGER_FWD=I.X_OIL_SLINGER_FWD, X_OIL_SLINGER_AFT=I.X_OIL_SLINGER_AFT,
        X_CENTER_MAIN_START=I.X_CRANK_CENTER_START, X_CENTER_MAIN_CENTER=I.X_CENTER_MAIN_CENTER,
        X_CENTER_MAIN_END=I.X_CRANK_CENTER_END, X_REAR_MAIN_START=I.X_CRANK_REAR_START,
        X_REAR_MAIN_CENTER=0.5 * (I.X_REAR_MAIN_START + I.X_REAR_MAIN_END),
        X_REAR_MAIN_END=I.X_CRANK_REAR_END, X_REAR_PILOT_SEAT=I.X_CRANK_REAR_END,
        X_CYL1=I.X_CYL1, X_CYL2=I.X_CYL2, X_CYL3=I.X_CYL3, X_CYL4=I.X_CYL4,
    )
    sizes = SimpleNamespace(
        crank_radius=S.crank_radius, crankpin_dia=S.crankpin_dia, crankpin_width=S.crankpin_width,
        main_journal_dia=S.main_journal_dia, crankpin_bore_id=S.crankpin_bore_id, crank_rear_counterbore_id=0.0,
    )
    return forging.body_values(stations, sizes, I.CYLINDERS, rear_end_holes(S.crank_gear_bolt_circle))


def _crankshaft_parts(flange, bushings, body, gear) -> list[bd.Shape]:
    """The crankshaft's solids at crank angle 0, from plain values."""
    return [
        forging._build_forged_crankshaft_solid(flange, bushings, body, "crankshaft_forging_13B47026"),
        forging._build_front_expansion_plug(flange),
        *forging._build_prop_flange_bushings(flange, bushings),
        *rear_gear_parts(*gear),
    ]


def build_crankshaft(crank_deg: float = 0.0) -> bd.Compound:
    parts = shared(
        _crankshaft_parts, forging.flange_values(I, S), forging.bushing_values(I.PROP_FLANGE_BUSHINGS), _body_values(),
        (int(S.crank_gear_teeth), I.GEAR_MODULE, I.X_CRANK_REAR_END, S.crank_gear_face_width, S.crank_gear_bolt_circle),
    )
    if abs(crank_deg) > 1e-9:
        parts = [p.rotate(bd.Axis.X, I.CRANK_ROTATION_SIGN * crank_deg) for p in parts]
    return bd.Compound(label=I.CRANKSHAFT_LABEL, children=with_motion(with_role(parts, "crankshaft"), "crank"))


def build_piston_rod(cylinder: int, crank_deg: float = 0.0) -> bd.Compound:
    return build_piston_rod_at_cylinder(cylinder, crank_deg, variant=ENGINE)


def build_camshaft(crank_deg: float = 0.0) -> bd.Compound:
    return camshaft.build_camshaft(ENGINE, crank_deg)


def build_pump_gear(crank_deg: float = 0.0) -> bd.Compound:
    return camshaft.build_pump_gear(ENGINE, crank_deg)


@model
def cranktrain() -> bd.Compound:
    """Zero-argument `cad` entrypoint: everything that turns or slides, at crank angle 0."""
    return bd.Compound(label="o320_h2ad_cranktrain", children=[
        build_crankshaft(), build_camshaft(), build_pump_gear(), *(build_piston_rod(n) for n in I.CYLINDERS)])


if __name__ == "__main__":
    cranktrain()
