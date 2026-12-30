"""How a cylinder sits on the crankcase: its base flange, the studs through it and what the nuts bear on.

Lycoming made two. The **wide** flange is thick and its nuts bear on it. The older **standard** flange ("narrow deck") is thin,
and its nuts bear on two curved plates, one above the cylinder and one below. The case's pad, the cylinder's flange and the
hardware all read the same `CylinderBase`, so they cannot disagree. An engine names its own in `interfaces.CYLINDER_BASE`; one that
does not has the wide flange.

The seat stands at the same place on both, `crankcase_deck_half_width` from the crankshaft: on a photograph of cylinder LW-12425
the lowest of 18 fins is about 48 mm above the seat, and the wide LW-12427 has the same 18 with the lowest at 47.6 mm.

Standard library only.
"""

from __future__ import annotations

from dataclasses import dataclass

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim
from families.lycoming_parallel_valve.reference_spec import R

DOC, REC = EvidenceStatus.DOCUMENTED, EvidenceStatus.RECONSTRUCTED
_RULER = "o540-a-narrow-deck-photos p. 2, plates 69531 beside a ruler, corrected for its tilt with both plates taken as one shape (+/- 1.5 mm)"
_CASE = "o540-a-narrow-deck-photos p. 1, 21 stud ends fitted together at the scale of the cylinder pitch"

NARROW: dict[str, Claim] = {
    "flange_thickness": in_claim("flange_thickness", 0.25, REC, "lw-12425-listing-photo: edge about 6.5 mm at the scale of the barrel's fins"),
    "flange_half_width": mm_claim("flange_half_width", 75.0, REC, "The same photograph: 149 mm across"),
    "flange_half_height": mm_claim("flange_half_height", 88.0, REC, _RULER),
    "flange_corner_x": mm_claim("flange_corner_x", 31.0, REC, _RULER),
    "flange_corner_z": mm_claim("flange_corner_z", 60.0, REC, _RULER),
    "large_stud_x": mm_claim("large_stud_x", 61.5, REC, f"{_CASE}: 60.7 mm; the wide case's 61.5, because the through studs serve a cylinder on each side"),
    "large_stud_z": mm_claim("large_stud_z", 55.8, REC, "The wide case's, for the same reason; the photograph is not square enough to tell them apart"),
    "small_stud_x": mm_claim("small_stud_x", 23.7, REC, f"{_CASE}: 23.6 mm; the ruler photograph's proportions give 23.4"),
    "small_stud_z": mm_claim("small_stud_z", 78.0, REC, f"{_RULER}: 21.9 mm beyond the large studs"),
    "plate_thickness": mm_claim("plate_thickness", 4.0, REC, "Edge of plate 69531 in PC-115-1 Fig. 18, at the scale of its length"),
    "plate_inner_radius": mm_claim("plate_inner_radius", 72.7, REC, _RULER),
    "plate_end_z": mm_claim("plate_end_z", 35.0, REC, _RULER),
    "plate_notch_half": mm_claim("plate_notch_half", 10.4, REC, _RULER),
    "plate_notch_z": mm_claim("plate_notch_z", 80.8, REC, _RULER),
    "through_stud_length": in_claim("through_stud_length", 9.875, DOC, "PC-115-1 Fig. 1, 66734"),
}
_N = {name: claim.value for name, claim in NARROW.items()}


@dataclass(frozen=True)
class HoldDownPlate:
    """One of the two curved plates under a standard-flange cylinder's nuts, upper one: x along the engine, z up."""

    number: str
    thickness: float
    inner_radius: float
    end_z: float
    notch_half: float
    notch_z: float


@dataclass(frozen=True)
class CylinderBase:
    """An octagonal flange, symmetric both ways, and its eight studs as (x, z, diameter) from the cylinder's axis."""

    kind: str
    thickness: float
    half_width: float
    half_height: float
    corner_x: float
    corner_z: float
    studs: tuple[tuple[float, float, float], ...] = ()  # empty: the engine's own `WIDE_DECK_STUD_PATTERN`
    plate: HoldDownPlate | None = None

    def outline(self, grow: float = 0.0, corner_grow: float = 0.0) -> list[tuple[float, float]]:
        w, h, kx, kz = self.half_width + grow, self.half_height + grow, self.corner_x + corner_grow, self.corner_z + corner_grow
        return [(-w, -kz), (-kx, -h), (kx, -h), (w, -kz), (w, kz), (kx, h), (-kx, h), (-w, kz)]

    @property
    def nut_seat(self) -> float:
        """How far above the case's pad the nuts bear."""
        return self.thickness + (self.plate.thickness if self.plate else 0.0)


WIDE_BASE = CylinderBase("wide", R.cylinder_flange_thickness, R.cylinder_flange_half_width, R.cylinder_flange_half_height,
                         R.cylinder_flange_corner_x, R.cylinder_flange_corner_y)
_LARGE, _SMALL = R.cyl_stud_large_dia, R.cyl_stud_small_dia
NARROW_BASE = CylinderBase(
    "narrow", _N["flange_thickness"], _N["flange_half_width"], _N["flange_half_height"], _N["flange_corner_x"], _N["flange_corner_z"],
    tuple((sx * _N[f"{size}_stud_x"], sz * _N[f"{size}_stud_z"], d) for size, d in (("large", _LARGE), ("small", _SMALL)) for sz in (1, -1) for sx in (1, -1)),
    HoldDownPlate("69531", _N["plate_thickness"], _N["plate_inner_radius"], _N["plate_end_z"], _N["plate_notch_half"], _N["plate_notch_z"]),
)
THROUGH_STUD_66734 = _N["through_stud_length"]


def base_of(interfaces) -> CylinderBase:
    return getattr(interfaces, "CYLINDER_BASE", WIDE_BASE)


def studs_of(interfaces) -> tuple[tuple[float, float, float], ...]:
    return tuple(base_of(interfaces).studs or interfaces.WIDE_DECK_STUD_PATTERN)
