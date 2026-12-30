"""O-320-H2AD oil pump and vacuum pump drive, filter and adapter, filler, breather elbow and fuel pump cover (PC-122-H Figs. 5, 13, 15, 16)."""

from __future__ import annotations

import build123d as bd
from cad import model

from accessories.champion_oil_filter.geometry import build_filter_parts
from core import materials as M
from core.part_motion import with_motion
from core.part_roles import with_role
from core.shared_parts import shared
from engines.lycoming_o320_h2ad import interfaces as I
from engines.lycoming_o320_h2ad.spec import S
from families.lycoming_76_series import oil_system as K
from families.lycoming_76_series.crankcase import NPT_3_4
from families.lycoming_76_series.engine_dress import breather_elbow_parts

TEETH = int(S.oil_impeller_teeth)
MODULE = S.pump_idler_offset / TEETH
RECESS = I.X_CRANKCASE_REAR + 0.8  # floor of the pump's recess in the case
IMPELLER_X = (RECESS - K.SEAT_GAP - S.oil_impeller_width, RECESS - K.SEAT_GAP)
IDLER_X = (IMPELLER_X[0] - 18.0, I.X_CRANKCASE_REAR + 9.0)
STEELS = ("#9ea4aa", "#c9ccd0")  # the bare and plated steel of the filter; its other parts are painted or paper
PUMP_BACK = -642.0  # the vacuum pump's pad
# The drive impeller holds a tooth towards the driven one at crank angle 0, and the driven one a gap towards it.
PHASE = {"pump": 0.0, "oil_impeller": 180.0 / TEETH}


def _turned(parts, key: str, crank_deg: float) -> list[bd.Shape]:
    turn = I.GEAR_TRAIN.angle(key, crank_deg)
    return [(p.rotate(bd.Axis.X, turn) if abs(turn) > 1e-9 else p).moved(bd.Location((0.0, *I.GEAR_TRAIN[key].center_yz))) for p in parts]


def build_pump_shaft(crank_deg: float = 0.0) -> bd.Compound:
    """What turns with the pump gear."""
    gear = (I.X_PUMP_GEAR_AFT, I.X_PUMP_GEAR_AFT + S.pump_gear_face_width)
    parts = shared(K.pump_drive_parts, gear, TEETH, MODULE, PHASE["pump"], IMPELLER_X, S.pump_shaft_dia, PUMP_BACK + 1.0)
    return bd.Compound(label="oil_pump_shaft", children=with_motion(with_role(_turned(parts, "pump", crank_deg), "timing_idler"), "gear", "pump"))


def build_driven_impeller(crank_deg: float = 0.0) -> bd.Compound:
    parts = shared(K.driven_impeller_parts, TEETH, MODULE, PHASE["oil_impeller"], IMPELLER_X, IDLER_X, S.pump_idler_shaft_dia)
    parts = _turned(parts, "oil_impeller", crank_deg)
    return bd.Compound(label="oil_pump_driven_impeller", children=with_motion(with_role(parts, "timing_idler"), "gear", "oil_impeller"))


def build_pump_body() -> bd.Compound:
    values = (("shaft", I.PUMP_CENTER_YZ), ("offset", S.pump_idler_offset), ("pad", I.PAD_X_REAR), ("recess", RECESS), ("back", PUMP_BACK),
              ("impeller_width", S.oil_impeller_width), ("impeller_tip", MODULE * (TEETH + 2 * 0.92)), ("pilot", S.pump_body_bore - 0.1),
              ("idler_aft", IDLER_X[0]), ("idler_dia", S.pump_idler_shaft_dia), ("shaft_dia", S.pump_shaft_dia), ("studs", I.PUMP_STUDS_YZ),
              ("dowels", I.PUMP_DOWELS_YZ), ("seal", (S.vacuum_seal_od, S.vacuum_seal_width)), ("vacuum", S.vacuum_stud_square))
    return bd.Compound(label="oil_pump_body", children=with_role(shared(K.pump_body_parts, values), "accessory_housing"))


def build_filter() -> bd.Compound:
    parts = [*shared(_adapter), *shared(_canister, (I.FILTER_SEAT_X, *I.FILTER_CENTER_YZ))]
    return bd.Compound(label="oil_filter_and_adapter", children=with_role(parts, "oil_filter"))


def _adapter() -> list[bd.Shape]:
    adapter, kit = K.filter_adapter_parts((("pad", I.X_CRANKCASE_REAR - 4.0), ("centre", I.FILTER_CENTER_YZ), ("holes", I.FILTER_HOLES_YZ), ("passages", I.FILTER_PASSAGES_YZ),
                                   ("bolt_tip", I.X_CRANKCASE_REAR + 8.5), ("filter_seat", I.FILTER_SEAT_X)))
    return [*adapter, *kit]  # one flat list: what `shared` can store


def _canister(seat: tuple) -> list[bd.Shape]:
    where, out = bd.Location(seat) * bd.Rot(Z=180), []
    for name, shape, colour in build_filter_parts("CH48103-1"):
        finish = "rubber_seal" if "seal" in name or "drainback" in name else "plated_bolt_steel" if colour in STEELS else "lycoming_gray_enamel"
        out.append(M.style(where * shape, f"CH48103_1_{name}", finish, colour))
    return out


def build_filler() -> bd.Compound:
    return bd.Compound(label="oil_filler", children=with_role(shared(K.filler_parts, *I.FILLER_XY, I.FILLER_BOSS_Z, I.GAGE_PATH_YZ), "oil_filler"))


def build_breather() -> bd.Compound:
    parts = shared(breather_elbow_parts, I.X_CRANKCASE_REAR, I.BREATHER_YZ, NPT_3_4, I.BREATHER_BEND, I.BREATHER_END)
    return bd.Compound(label="crankcase_breather", children=with_role(parts, "breather"))


def build_fuel_pump_cover() -> bd.Compound:
    parts = shared(K.fuel_pump_cover_parts, I.FUEL_PUMP_PAD_XZ, I.FUEL_PUMP_WINDOW, I.FUEL_PUMP_FACE_Y, I.FUEL_PUMP_BOLTS_XZ)
    return bd.Compound(label="fuel_pump_cover", children=with_role(parts, "crankcase_half", "left"))


@model
def oil_system() -> bd.Compound:
    return bd.Compound(label="oil_system", children=[build_pump_shaft(), build_driven_impeller(), build_pump_body(), build_filter(), build_filler(), build_breather(), build_fuel_pump_cover()])


if __name__ == "__main__":
    print(oil_system().label)
