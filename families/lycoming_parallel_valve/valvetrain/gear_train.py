"""Rear timing and accessory gear train of the Lycoming 320 parallel-valve engines, as one graph (issue #205).

The single source for which gears the web bakes turn, about which axis, and how fast. Shaft centres and tooth
counts come from the same interfaces the CAD builds the gears from (`camshaft.py`, `crankshaft.py`), so the
animation pivots each gear on the axis its solid is built around.

    13T crank gear 13S19646 (on the crankshaft)
      -> 26T upper-left idler 75072 (with the fuel-pump eccentric) -> 26T cam gear LW-18840
      -> 26T lower-right idler 74996

Speeds follow from the graph (`core.gear_train`): idlers 1/2 crank speed against the crank, camshaft 1/2 crank speed
with the crank, which is what `camshaft.cam_rotation_deg` builds the lobes with. Tooth counts: Lycoming 60294-7
Figs. 2-6 and 2-10 (issue #230).

Not in the graph because the models have no solids for them: the magneto drive gears and the oil-pump gears inside
the 78528 pump body. The 61174 oil-pump drive shaft is modelled; it is keyed into the crank gear's slotted hub
and turns with it, so it rides on the crank gear.

Pure arithmetic on interfaces and spec values: importing this builds no solid.
"""

from __future__ import annotations

from core.gear_train import Gear, GearTrain
from families.lycoming_parallel_valve import reference_interfaces as I
from families.lycoming_parallel_valve.reference_spec import R as S

CAM_CENTER_YZ = (0.0, S.camshaft_z)
IDLER_UL_YZ, IDLER_LR_YZ = I.IDLER_GEAR_CENTERS_YZ

GEAR_TRAIN = GearTrain(
    crank_sign=I.CRANK_ROTATION_SIGN,
    gears=(
        Gear(
            "crank", ("rear_timing_gear_13s19646",), (0.0, 0.0), I.CRANK_GEAR_TEETH, None,
            riders=("rear_gear_lockplate_lw18639", "rear_gear_bolt_std2246", "61174_oil_pump_drive_shaft"),
            evidence="documented: 13T, Lycoming 60294-7-13 Figs. 2-6 and 2-10",
        ),
        Gear(
            "idler_ul", ("idler_gear_ul_75072",), IDLER_UL_YZ, I.IDLER_GEAR_TEETH, "crank",
            riders=("idler_bushing_77309_ul_75072",),
            evidence="documented: 26T (3.250 in PD), Lycoming 60294-7-13 Figs. 2-6 and 2-10; the eccentric's "
                     "0.50:1 fuel-pump drive, Fig. 2-7",
        ),
        Gear(
            "idler_lr", ("idler_gear_lr_74996",), IDLER_LR_YZ, I.IDLER_GEAR_TEETH, "crank",
            riders=("idler_bushing_77309_lr_74996",),
            evidence="documented: 26T (3.250 in PD), Lycoming 60294-7-13 Figs. 2-6 and 2-10",
        ),
        Gear(
            "cam", ("camshaft_gear_lw18840",), CAM_CENTER_YZ, I.CAM_GEAR_TEETH, "idler_ul",
            riders=("cam_gear_bolt_", "tachometer_drive_shaft_76121"),
            evidence="documented: 26T, 0.50:1, Lycoming 60294-7-13 Figs. 2-6, 2-7 and 2-10",
        ),
    ),
)

# The gears the web bakes turn with the crank or camshaft code they already had; the rest turn from the graph.
# `scripts/check_gear_train_motion.py` proves both against this graph.
CRANK_DRIVEN = ("crank",)
CAM_DRIVEN = ("cam",)
GRAPH_DRIVEN = tuple(g.key for g in GEAR_TRAIN.gears if g.key not in CRANK_DRIVEN + CAM_DRIVEN)


def pivot_m(key: str) -> tuple[float, float, float]:
    """Shaft axis point (engine metres, X = 0) the bakes recentre a gear's mesh on."""
    y, z = GEAR_TRAIN[key].center_yz
    return (0.0, y / 1000.0, z / 1000.0)
