"""The rear gear train of the wide-deck engines with six cylinders: tooth counts, shafts and speeds, as plain values.

    13T crankshaft gear 13S19647
      -> 26T front row of the left idler 71668 -> 26T camshaft gear          (camshaft 0.5 to 1)
      -> 26T front row of the right idler 71668
    36T rear row of either idler -> 12T magneto gear                         (magnetos 1.5 to 1)
    36T gear at the camshaft's front -> 19T governor idler LW-10541, then a pair of equal bevel gears  (governor 0.947 to 1)
    or, on the older cases, 43T there -> 24T governor idler 70388                                      (governor 0.896 to 1)

A six turns its magnetos half as fast again as a four, so each idler has a second, larger row for them. Lycoming 60294-7-13
Fig. 2-8 draws the train and gives the ratios, but no tooth counts. These are the whole numbers that give every published
ratio at once: 0.500, 1.500, 1.300 for a vacuum pump (26 on 10) and 1.385 for a hydraulic pump (36 on 13). The 36 was also
counted on a photograph of an idler, and the governor's 19 on its figure. Dossiers 07 and 10 of the O-540-A4E5 have the working.

Importing this builds no solid.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import acos, atan2, cos, hypot, sin, sqrt

from core.gear_train import Gear, GearTrain
from families.lycoming_parallel_valve.wide_deck.housing_stations import VACUUM_YZ
from families.lycoming_parallel_valve.wide_deck.spec import S

CRANK_T, IDLER_T, IDLER_MAGNETO_T, CAM_T, MAGNETO_T = 13, 26, 36, 26, 12
MODULE = 25.4 / 8.0           # documented: 26T is 3.250 in across, 60294-7-13 Fig. 2-10
MAGNETO_MODULE = 25.4 / 10.0  # derived: Fig. 2-8 draws the rear row 1.11 times the front one, 3.60 in for 36 teeth
CRANK_TO_IDLER = (CRANK_T + IDLER_T) * MODULE / 2.0
IDLER_TO_CAM = (IDLER_T + CAM_T) * MODULE / 2.0
IDLER_TO_MAGNETO = (IDLER_MAGNETO_T + MAGNETO_T) * MAGNETO_MODULE / 2.0


def _between(a: tuple[float, float], ra: float, b: tuple[float, float], rb: float, side: int) -> tuple[float, float]:
    """The point `ra` from `a` and `rb` from `b`, on the given side of the line from `a` to `b`."""
    dy, dz = b[0] - a[0], b[1] - a[1]
    d = hypot(dy, dz)
    turn = atan2(dz, dy) + side * acos((d * d + ra * ra - rb * rb) / (2.0 * d * ra))
    return a[0] + ra * cos(turn), a[1] + ra * sin(turn)


CAM_YZ = (0.0, S.camshaft_z)
# derived: each idler stands where it meets the crankshaft gear and its other gear. The left one meets the camshaft's, and its
# magneto stands where the teeth need it, at the height measured on the four (`housing_stations.MAGNETO_YZ`): 97.5 mm out,
# against 97.0 there and 98.6 on photograph 01. The right magneto mirrors the left, and the right idler meets it.
IDLER_LEFT_YZ = _between((0.0, 0.0), CRANK_TO_IDLER, CAM_YZ, IDLER_TO_CAM, -1)
MAGNETO_YZ = (IDLER_LEFT_YZ[0] + sqrt(IDLER_TO_MAGNETO ** 2 - (16.0 - IDLER_LEFT_YZ[1]) ** 2), 16.0)
GOV_DRIVER_T, GOV_IDLER_T, GOV_BEVEL_T, GOV_MODULE = 36, 19, 17, 25.4 / 12.0  # the 12 pitch and the 17 are reconstructed
GOVERNOR_XZ = (-65.5, 69.0)   # reconstructed: the governor's axis, across the engine (`six_case`)
# derived: on the governor's axis, where its spur gear meets the camshaft's: 36.6 mm left of the split, 33 on PC-515-A4E5 Fig. 2
GOV_IDLER_YZ = (sqrt(((GOV_DRIVER_T + GOV_IDLER_T) * GOV_MODULE / 2.0) ** 2 - (S.camshaft_z - GOVERNOR_XZ[1]) ** 2), GOVERNOR_XZ[1])


@dataclass(frozen=True)
class GovernorDrive:
    """One of the two governor drives: the camshaft's front gear and the idler it turns. Both stand on the same shafts, so the teeth's size follows."""

    driver_teeth: int
    idler_teeth: int
    idler: str
    driven: str
    shaft: str
    bushed: bool       # the idler turns on a fixed shaft; if not, it is keyed to a shaft that turns in the case
    evidence: str

    @property
    def module(self) -> float:
        return GOV_MODULE * (GOV_DRIVER_T + GOV_IDLER_T) / (self.driver_teeth + self.idler_teeth)


GOVERNOR_0947 = GovernorDrive(GOV_DRIVER_T, GOV_IDLER_T, "LW-10541", "LW-10442", "LW-14021", True,
                              "derived: 0.947 to 1, Lycoming 60297-43 App. A; 19T counted on PC-515-A4E5 Fig. 2")
GOVERNOR_0895 = GovernorDrive(43, 24, "70388", "70389", "70384", False,
                              "derived: 0.895 to 1, Lycoming 60297-10; PC-115-1 Fig. 6, laid flat, shows 23 or 24 teeth, and 43 on 24 gives 0.896")
IDLER_RIGHT_YZ = _between((0.0, 0.0), CRANK_TO_IDLER, (-MAGNETO_YZ[0], MAGNETO_YZ[1]), IDLER_TO_MAGNETO, 1)


VACUUM_TEETH = 10      # on the camshaft's gear; it turns 1.30 times crank speed, as 60297-10 lists, and stands 0.4 mm further out than full depth


def gear_train(crank_sign: int, governor: GovernorDrive = GOVERNOR_0947, camshaft: str = "15n23374", right_magneto: str = "lw-19100",
               fuel_pump_idler: str = "", vacuum_drive: str = "") -> GearTrain:
    """The train of an engine with this governor drive. The others are part numbers, in small letters: its camshaft, its right magneto's gear, the
    left idler if that one works a fuel pump, and the vacuum pump's gear if it has one."""
    fig = "Lycoming 60294-7-13 Fig. 2-8"
    return GearTrain(crank_sign=crank_sign, gears=(
        Gear("crank", ("13s19647_crankshaft_gear",), (0.0, 0.0), CRANK_T, None, evidence=f"derived: 0.50 to 1 with 26T, {fig}"),
        Gear("idler_ul", (f"{fuel_pump_idler or 71668}_idler_gear_left",), IDLER_LEFT_YZ, IDLER_T, "crank", evidence=f"derived: {fig}; rear row 36T, counted"),
        Gear("idler_lr", ("71668_idler_gear_right",), IDLER_RIGHT_YZ, IDLER_T, "crank", evidence=f"derived: {fig}; rear row 36T, counted"),
        Gear("cam", (f"{camshaft}_camshaft",), CAM_YZ, CAM_T, "idler_ul", evidence=f"derived: 0.50 to 1, {fig}"),
        Gear("gov_idler", (governor.idler.lower(),), GOV_IDLER_YZ, governor.idler_teeth, "cam", driver_teeth=governor.driver_teeth, evidence=governor.evidence),
        *(Gear(key, (f"{number}_magneto_gear_{'left' if side > 0 else 'right'}",), (side * MAGNETO_YZ[0], MAGNETO_YZ[1]), MAGNETO_T, idler, driver_teeth=IDLER_MAGNETO_T,
               evidence=f"derived: 1.50 to 1 from 36T, {fig}")
          for key, number, side, idler in (("mag_left", "lw-19096", 1, "idler_ul"), ("mag_right", right_magneto, -1, "idler_lr"))),
        *([Gear("vacuum", (vacuum_drive,), VACUUM_YZ, VACUUM_TEETH, "cam", evidence="derived: 1.30 to 1, Lycoming 60297-10")] if vacuum_drive else []),
    ))
