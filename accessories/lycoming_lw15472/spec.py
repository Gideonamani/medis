"""Evidence-tagged dimensions for the Lycoming LW-15472 fuel pump (millimetres).

Sources: Lycoming PC-203-6 Fig. 17 and Fig. 5 and the 60294-7 overhaul manual (opened, see research/01_lw15472.md);
the owner's LW-15472 research dossier, a compilation whose figures are leads; the dossier's six studio photographs of
an AF15472 (the PMA equivalent) and the SB-548A line drawing; and three photographs of a pump's insides the owner
sent on 23 Dec 2026.

No published drawing gives a dimension of the pump. The outside is `reconstructed` from the photographs, scaled so the
two flange holes sit 48 mm apart, which is the spacing the repository's accessory-housing pad already uses (itself
unverified). The inside follows the owner's photographs where they show a part, and a standard AC dual-diaphragm pump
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
PHOTOS = "AF15472 studio photographs in the owner's dossier, scaled to the 48 mm hole spacing (proportions only)"
INSIDE = "owner's photographs of a pump's insides, 23 Dec 2026 (topology and proportions, no scale)"
AC = "standard AC dual-diaphragm pump layout (not shown by any source for this part)"
PAD = "families/lycoming_parallel_valve/accessory_housing.py fuel pump pad (unverified)"

CLAIMS: dict[str, Claim] = {
    # Mounting (local frame: pump mounting face at X = 0, arm toward +X, Z up as installed, holes along Y).
    "bolt_spacing": mm_claim("bolt_spacing", 48.0, REC, f"{PAD}; the photographs agree in proportion"),
    "bolt_hole": mm_claim("bolt_hole", 10.3, DER, f"{IPC}: 3/8-16 STD-1882 screw, clearance hole"),
    "screw_diameter": mm_claim("screw_diameter", 9.525, D, f"{IPC}: 3/8-16 x 1-9/32 STD-1882"),
    "screw_length": mm_claim("screw_length", 32.54, D, f"{IPC}: 1-9/32 in under the head"),
    "gasket_thickness": mm_claim("gasket_thickness", 0.8, ILL, "60096 thickness is not published"),
    "flange_thickness": mm_claim("flange_thickness", 9.0, REC, PHOTOS),
    "flange_top": mm_claim("flange_top", 43.0, REC, f"{PHOTOS}: flange top above the hole line"),
    # Envelope.
    "stack_axis_x": mm_claim("stack_axis_x", -44.0, REC, f"{PHOTOS}: diaphragm axis behind the mounting face"),
    "stack_radius": mm_claim("stack_radius", 40.0, REC, f"{PHOTOS}: lower body diameter 80 mm"),
    "clamp_radius": mm_claim("clamp_radius", 43.5, REC, f"{PHOTOS}: diaphragm clamp ring, just behind the mounting face"),
    "diaphragm_z": mm_claim("diaphragm_z", -32.0, REC, f"{PHOTOS}: clamp ring height"),
    "body_bottom_z": mm_claim("body_bottom_z", -72.0, REC, PHOTOS),
    "dome_top_z": mm_claim("dome_top_z", 39.0, REC, f"{PHOTOS}; SB-548A Fig. 1"),
    "port_drill": mm_claim("port_drill", 11.11, DER, f"{RESEARCH}: 1/4 NPT ports (dossier, partial), 7/16 in tap drill"),
    "vent_drill": mm_claim("vent_drill", 8.73, DER, f"{RESEARCH}: 1/8 NPT vent drain (dossier, partial), 11/32 in drill"),
    # Inside.
    "diaphragm_radius": mm_claim("diaphragm_radius", 34.0, ILL, f"{INSIDE}: diaphragm with protector plate; size {AC}"),
    "protector_plate_radius": mm_claim("protector_plate_radius", 26.0, ILL, INSIDE),
    "spring_coil_radius": mm_claim("spring_coil_radius", 21.0, ILL, f"{INSIDE}: large coil spring under the diaphragm"),
    "spring_free_height": mm_claim("spring_free_height", 21.0, ILL, AC),
    "rod_diameter": mm_claim("rod_diameter", 6.0, ILL, f"{INSIDE}: pull rod through the diaphragm"),
    "valve_offset": mm_claim("valve_offset", 20.0, ILL, f"{AC}: inlet and outlet valves either side of the axis"),
    "valve_lift": mm_claim("valve_lift", 1.2, ILL, "Check valve lift, exaggerated to be seen"),
    "pivot_x": mm_claim("pivot_x", -15.0, REC, f"{PHOTOS}: pivot pin just behind the flange"),
    "pivot_z": mm_claim("pivot_z", 17.0, REC, PHOTOS),
    "arm_top_z": mm_claim("arm_top_z", 27.0, REC, f"{PHOTOS}: arm about 16 mm below the flange top"),
    "arm_tip_x": mm_claim("arm_tip_x", 50.0, REC, f"{PHOTOS}: arm about 60 mm proud of the flange"),
    # Drive (O-320 placement; see engines/lycoming_o320_e2d/subassemblies/fuel_pump.py).
    "plunger_x": mm_claim("plunger_x", 43.65, DER, "O-320 model: 61544 plunger axis ahead of the pad face"),
    "plunger_diameter": mm_claim("plunger_diameter", 8.7, ILL, "61544 photograph, length about 14 diameters"),
    "eccentric_throw": mm_claim("eccentric_throw", 4.5, ILL, "75072 idler hub eccentric (camshaft._idler)"),
    "eccentric_radius": mm_claim("eccentric_radius", 17.5, ILL, "75072 idler hub eccentric (camshaft._idler)"),
    "eccentric_y": mm_claim("eccentric_y", -15.55, DER, "O-320 model: left idler gear centre inboard of the pad centre"),
    "eccentric_z": mm_claim("eccentric_z", 149.11, DER, "O-320 model: left idler gear centre above the pad centre"),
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
