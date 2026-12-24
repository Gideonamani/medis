"""Evidence-tagged specification for the Lycoming O-320-H2AD, 76 series (millimetres). Issue #450, slice 3.

This engine is its own family (`research/01_architecture_and_sources.md`): it starts from no other engine's claims.
`SHARED` names the few it takes from the parallel-valve baseline, each for a part with the same Lycoming number or a
size its own chart in the table of limits repeats.

Lengths marked `reconstructed` from PC-122-H Fig. 6 are scaled from that figure, a square-on view into the right case
half. Two sizes known from elsewhere give its scale and agree within 0.7 %: the main bearing bore (SSP-1776-5 ref. 500)
and the pitch between the cylinder openings. `research/02_case_drawing_measurements.md` has the readings.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim, scalar_claim
from families.lycoming_parallel_valve.baseline_spec import BASELINE

D = EvidenceStatus.DOCUMENTED
DRV = EvidenceStatus.DERIVED
REC = EvidenceStatus.RECONSTRUCTED
U = EvidenceStatus.UNRESOLVED

LIMITS = "SSP-1776-5 chart BD, ref. "
GEARS = "60294-9 (August 1977) Fig. 2-2"
FIG6 = "PC-122-H Fig. 6, scaled (research/02), "

# 78030-S rods with their bearings and bolts, and the piston pin, are the D2J's part numbers (PC-122-H Figs. 7 and 8).
# Crankpin 2.1235-2.125 in and journal 2.3745-2.376 in are the same in chart BD as in chart G.
SHARED = (
    "crank_radius", "crankpin_dia", "main_journal_dia", "conrod_length", "conrod_big_end_bore", "conrod_big_end_width",
    "conrod_small_end_width", "conrod_bolt_dia", "piston_pin_dia",
)

SPEC: dict[str, Claim] = {name: BASELINE[name] for name in SHARED}
SPEC.update({
    "bore": in_claim("bore", 5.125, D, "Cessna D2065-3-13 p. 11-8"),
    "stroke": in_claim("stroke", 3.875, D, "Cessna D2065-3-13 p. 11-8"),
    "compression_ratio": scalar_claim("compression_ratio", 9.0, ":1", D, "SSP-110-3 p. 9; PC-122-H Fig. 7 (piston 14D23914)"),
    "rated_hp": scalar_claim("rated_hp", 160.0, "hp", D, "SSP-110-3 p. 9"),
    "rated_rpm": scalar_claim("rated_rpm", 2700.0, "rpm", D, "SSP-110-3 p. 9"),
    "main_case_bore": in_claim(
        "main_case_bore", 2.5665, D, LIMITS + "500 (2.566-2.567 in)",
        notes="One size for all the saddles: Fig. 6 draws them equal, unlike the D2J's.",
    ),

    # Gears
    "crank_gear_teeth": scalar_claim("crank_gear_teeth", 21, "teeth", D, GEARS),
    "pump_gear_teeth": scalar_claim("pump_gear_teeth", 16, "teeth", D, GEARS),
    "cam_gear_teeth": scalar_claim("cam_gear_teeth", 42, "teeth", D, GEARS),
    "magneto_gear_teeth": scalar_claim("magneto_gear_teeth", 21, "teeth", DRV, GEARS + ": ratio 1:1 to the 21T crank gear; count not printed"),
    "gear_diametral_pitch": scalar_claim(
        "gear_diametral_pitch", 8.0, "/in", REC,
        f"{GEARS} draws crank to camshaft at 39.8 modules, and Fig. 6 of PC-122-H at 5.00 to 5.03 in: 7.9 to 8.0 per inch",
        notes="8 is the standard pitch there, and the other 320 engines' too. One gear's outside diameter would confirm it.",
    ),
    "camshaft_z": in_claim(
        "camshaft_z", 5.0, REC, FIG6 + "5.00 in by the main bore, 5.03 in by the cylinder pitch", notes="40 modules at 8 per inch.",
    ),
    "camshaft_case_bore": mm_claim("camshaft_case_bore", 26.0, REC, FIG6 + "59.7 units"),
    "magneto_shaft_clock_deg": scalar_claim(
        "magneto_shaft_clock_deg", 48.2, "deg", REC, GEARS + ": below horizontal, to the right of the crankshaft",
        notes="A diagram, not a drawing. Confirm from the case rear before the magneto pad is cut.",
    ),

    # Lifters
    "tappet_body_od": in_claim("tappet_body_od", 0.87425, D, LIMITS + "511 (.8740-.8745 in)"),
    "tappet_bore_id": in_claim(
        "tappet_bore_id", 0.8764, D, LIMITS + "511 (.8755-.8773 in)",
        notes="The bore Fig. 6 shows from inside the case, 22.5 mm scaled. Where the .9545-.9555 in bore is: unresolved.",
    ),
    "tappet_half_spacing_x": mm_claim("tappet_half_spacing_x", 31.0, REC, FIG6 + "143.4 and 142.2 units between a cylinder's two bores"),

    # Stations along the crankshaft
    "cyl_bank_pitch_x": in_claim(
        "cyl_bank_pitch_x", 7.132, REC, "The other four-cylinder 320 crankshafts, SB-475C Fig. 7",
        notes="PC-122-H Fig. 6 gives 7.10 in when scaled by the main bore instead.",
    ),
    "cyl_bank_stagger_x": mm_claim(
        "cyl_bank_stagger_x", 60.0, REC, FIG6 + "58.8 to 61.6 mm, taking the centre main midway between cylinders 2 and 3",
        notes="Only the right half is drawn. The D2J's is 58.",
    ),
    "front_main_end": mm_claim("front_main_end", 157.7, REC, FIG6 + "aft of the case nose"),
    "cyl1_station": mm_claim("cyl1_station", 195.6, REC, FIG6 + "No. 1 cylinder opening, aft of the case nose"),
    "center_main_saddle_length": mm_claim("center_main_saddle_length", 33.5, REC, FIG6 + "77.1 units"),
    "rear_main_start": mm_claim("rear_main_start", 481.0, REC, FIG6 + "aft of the case nose"),
    "rear_main_end": mm_claim("rear_main_end", 513.3, REC, FIG6 + "aft of the case nose"),
    "crankcase_length": mm_claim("crankcase_length", 579.8, REC, FIG6 + "nose face to rear face, the gear chamber included"),

    # Case outline
    "thru_stud_z": mm_claim("thru_stud_z", 57.3, REC, FIG6 + "57.4 above and 57.3 below the crankshaft"),
    "crankcase_top_z": mm_claim("crankcase_top_z", 174.5, REC, FIG6 + "upper rail over the cylinders"),
    "crankcase_rear_top_z": mm_claim("crankcase_rear_top_z", 213.6, REC, FIG6 + "over the gear chamber"),
    "sump_flange_z": mm_claim("sump_flange_z", -149.4, REC, FIG6 + "lower face of the case"),
    "crankcase_cyl_spigot_bore": mm_claim("crankcase_cyl_spigot_bore", 136.4, REC, FIG6 + "314 units"),
    "crankcase_deck_half_width": mm_claim(
        "crankcase_deck_half_width", 108.0, U, "The D2J's, as a placeholder",
        notes="No view across this case is dimensioned or square-on. Do not machine a cylinder pad from it.",
    ),
})


class _SpecAccessor:
    def __getattr__(self, name: str) -> float:
        if name in SPEC:
            return float(SPEC[name].value)
        raise AttributeError(f"Unknown O-320-H2AD spec parameter: '{name}'")

    def claim(self, name: str) -> Claim:
        return SPEC[name]


S = _SpecAccessor()
