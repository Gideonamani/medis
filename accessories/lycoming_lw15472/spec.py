"""Evidence-tagged dimensions for the Lycoming LW-15472 fuel pump (millimetres).

Sources: Lycoming PC-203-6 Fig. 17 and Fig. 5 and the 60294-7 overhaul manual (opened, see research/01_lw15472.md);
the owner's LW-15472 research dossier, a compilation whose figures are leads; the dossier's six studio photographs of
an AF15472 (the PMA equivalent) and the SB-548A line drawing; and three photographs of a pump's insides the owner
sent on 23 Dec 2026.

No published drawing gives a dimension of the pump, but Superior L01-02 Rev. B Figs. 1 and 2 draw the pad it bolts to square
on: its two screws are 44.3 mm apart. The outside is `reconstructed` from the photographs, scaled so the two flange holes
sit that far apart. (It was first scaled to 48 mm, a guess at the same pad; `SCALE` takes those numbers to the real size.)
The inside follows the owner's photographs where they show a part, and a standard AC dual-diaphragm pump
where they do not (`illustrative`).
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, mm_claim, scalar_claim

D = EvidenceStatus.DOCUMENTED
DER = EvidenceStatus.DERIVED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE

RESEARCH = "research/01_lw15472.md"
IPC = "Lycoming PC-203-6 Fig. 17 (60096, LW-15472, 2x STD-33, 2x STD-1882)"
PHOTOS = "AF15472 studio photographs in the owner's dossier, scaled to the 44.3 mm hole spacing (proportions only)"
INSIDE = "owner's photographs of a pump's insides, 23 Dec 2026 (topology and proportions, no scale)"
AC = "standard AC dual-diaphragm pump layout (not shown by any source for this part)"
PAD = "Superior L01-02 Rev. B Figs. 1 and 2, the pad's two screws, both views within 0.2 mm (superior-l01-02)"
SIDE = "AF15472 side photograph, on the scale of the flange's height"
STATIONS = "wide_deck/housing_stations.py FUEL_PUMP_* and the left idler gear's centre, turned into the pump's frame"

# The model was drawn with its flange holes 48 mm apart. Sizes read off the photographs are given as drawn, times this.
DRAWN_SPACING = 48.0
BOLT_SPACING = 44.3
SCALE = BOLT_SPACING / DRAWN_SPACING


def drawn(name: str, value: float, status: EvidenceStatus, source: str) -> Claim:
    """A size on the model as drawn, brought to the real screw spacing."""
    return mm_claim(name, value * SCALE, status, source)


CLAIMS: dict[str, Claim] = {
    # Mounting (local frame: pump mounting face at X = 0, arm toward +X, Z up as installed, holes along Y).
    "bolt_spacing": mm_claim("bolt_spacing", BOLT_SPACING, REC, f"{PAD}; the 60096 gasket's photograph agrees: its holes come out 10.4 mm"),
    "bolt_hole": mm_claim("bolt_hole", 10.3, DER, f"{IPC}: 3/8-16 STD-1882 screw, clearance hole"),
    "screw_diameter": mm_claim("screw_diameter", 9.525, D, f"{IPC}: 3/8-16 x 1-9/32 STD-1882"),
    "screw_length": mm_claim("screw_length", 32.54, D, f"{IPC}: 1-9/32 in under the head"),
    "gasket_thickness": mm_claim("gasket_thickness", 0.8, ILL, "60096 thickness is not published"),
    "flange_thickness": drawn("flange_thickness", 9.0, REC, PHOTOS),
    "flange_top": drawn("flange_top", 43.0, REC, f"{PHOTOS}: flange top above the hole line"),
    # Envelope.
    "stack_axis_x": drawn("stack_axis_x", -44.0, REC, f"{PHOTOS}: diaphragm axis behind the mounting face"),
    "stack_radius": drawn("stack_radius", 40.0, REC, f"{PHOTOS}: lower body diameter 80 mm"),
    "clamp_radius": drawn("clamp_radius", 43.5, REC, f"{PHOTOS}: diaphragm clamp ring, just behind the mounting face"),
    "diaphragm_z": drawn("diaphragm_z", -32.0, REC, f"{PHOTOS}: clamp ring height"),
    "body_bottom_z": drawn("body_bottom_z", -72.0, REC, PHOTOS),
    "dome_top_z": drawn("dome_top_z", 39.0, REC, f"{PHOTOS}; SB-548A Fig. 1"),
    "port_drill": mm_claim("port_drill", 11.11, DER, f"{RESEARCH}: 1/4 NPT ports (dossier, partial), 7/16 in tap drill"),
    "vent_drill": mm_claim("vent_drill", 8.73, DER, f"{RESEARCH}: 1/8 NPT vent drain (dossier, partial), 11/32 in drill"),
    # Inside.
    "diaphragm_radius": drawn("diaphragm_radius", 34.0, ILL, f"{INSIDE}: diaphragm with protector plate; size {AC}"),
    "protector_plate_radius": drawn("protector_plate_radius", 26.0, ILL, INSIDE),
    "spring_coil_radius": drawn("spring_coil_radius", 21.0, ILL, f"{INSIDE}: large coil spring under the diaphragm"),
    "spring_free_height": drawn("spring_free_height", 21.0, ILL, AC),
    "rod_diameter": drawn("rod_diameter", 6.0, ILL, f"{INSIDE}: pull rod through the diaphragm"),
    "valve_offset": drawn("valve_offset", 20.0, ILL, f"{AC}: inlet and outlet valves either side of the axis"),
    "valve_lift": drawn("valve_lift", 1.2, ILL, "Check valve lift, exaggerated to be seen"),
    "pivot_x": drawn("pivot_x", -15.0, REC, f"{PHOTOS}: pivot pin just behind the flange"),
    "pivot_z": drawn("pivot_z", 17.0, REC, PHOTOS),
    "arm_top_z": mm_claim("arm_top_z", 24.9, REC, f"The crest of the arm's tip above the screw line with the plunger up. {SIDE} has it at 27.9 "
                          "with nothing on it; the plunger's head must clear the end of its guide (L01-02 Fig. 2), 3 mm lower"),
    "arm_tip_x": mm_claim("arm_tip_x", 61.0, REC, f"{SIDE}: the arm's end ahead of the mounting face"),
    # Drive (O-320 placement; see engines/lycoming_o320_e2d/subassemblies/fuel_pump.py).
    "plunger_x": mm_claim("plunger_x", 55.3, REC, f"{SIDE}: the crest of the arm's tip, where the plunger stands"),
    "plunger_diameter": mm_claim("plunger_diameter", 7.90, DER, "Superior L01-02 Fig. 2: bore .3125-.3135 in, .0015-.0050 in clearance"),
    "plunger_head_diameter": mm_claim("plunger_head_diameter", 10.6, REC, "61544 photograph: 1.35 shaft diameters"),
    "plunger_head_height": mm_claim("plunger_head_height", 2.9, REC, "61544 photograph: 0.37 shaft diameters"),
    "plunger_slant_deg": scalar_claim("plunger_slant_deg", 2.1, "deg", DER, f"{STATIONS}: the pad leans 6.1 deg, the guide 4.0"),
    "eccentric_throw": mm_claim("eccentric_throw", 4.5, ILL, "75072 idler hub eccentric (camshaft._idler)"),
    "eccentric_radius": mm_claim("eccentric_radius", 17.5, ILL, "75072 idler hub eccentric (camshaft._idler)"),
    "eccentric_y": mm_claim("eccentric_y", 3.76, DER, STATIONS),
    "eccentric_z": mm_claim("eccentric_z", 126.93, DER, STATIONS),
    "operating_pressure_psi_low": scalar_claim("operating_pressure_psi_low", 4.0, "psi", REC, f"{RESEARCH}: dossier p. 3"),
    "operating_pressure_psi_high": scalar_claim("operating_pressure_psi_high", 6.0, "psi", REC, f"{RESEARCH}: dossier p. 3"),
}

PART_NUMBERS = {
    "pump": "LW-15472",
    "ac": ("41271", "6441271"),
    "pma": "AF15472",
    "gasket": "60096",
    "plunger": "61544",
    "screw": "STD-1882",
    "washer": "STD-33",
}


def dim(name: str) -> float:
    claim = CLAIMS[name]
    return claim.mm if claim.unit in ("mm", "in") else float(claim.value)
