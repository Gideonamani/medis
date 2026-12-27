"""Evidence-tagged dimensions of what the Archer III (PA-28-181, 2890206 and up) has different from the Archer II ahead of
the firewall: cowling, exhaust, induction inlet, front baffles and oil cooler. Everything else comes from `spec.py`.

`measured` values come from three photographs of one Archer III taken by one photographer within 48 seconds (owner's files
1000292199 to 1000292201, Malaysia, 31 July 2013). Their three camera positions, one skin and the shared landmarks were
solved together, scaled by the 76 in propeller and anchored to the firewall section the Archer II has in Piper's Fig. 6-3; crown and belly were refitted afterwards.
The landmarks agree to about 7 px at worst, 2 to 3 px typically; a pixel is 4 to 5 mm. See research/03.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim, scalar_claim

DRV = EvidenceStatus.DERIVED
M = EvidenceStatus.MEASURED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE

_FIT = "Three-photograph fit, owner's 1000292199-201 (research/03)"
_SIDE = "Owner's photograph 1000292206 (same aircraft, starboard, cowling off)"
_COOLER = "Owner's photograph 1000292203 (Archer III, port rear, cowling off)"
_FRONT = "Owner's photograph 1000292205 (Archer III, from ahead, cowling off)"

ARCHER3_COWLING: dict[str, Claim] = {
    "split_nose_z": mm_claim("split_nose_z", 0.0, M, f"{_FIT}: the seam runs through the middle of both inlets"),
    "split_aft_z": mm_claim("split_aft_z", -75.0, M, f"{_FIT}: -63 at the firewall, drawn at the Archer II's seam height on the shared firewall"),
    "nose_opening_dia": mm_claim("nose_opening_dia", 330.0, DRV, "Opening behind the spinner: 5 mm round the 319 mm starter ring gear, hidden behind the spinner's skirt"),
    "inlet_x": mm_claim("inlet_x", 17.0, M, f"{_FIT}: centre of the inlet's lip at X 8, drawn 9 mm further forward to stand just proud of the nose"),
    "inlet_y": mm_claim("inlet_y", 316.0, M, f"{_FIT}: 317"),
    "inlet_z": mm_claim("inlet_z", 8.0, M, f"{_FIT}: 11"),
    "inlet_throat_r": mm_claim("inlet_throat_r", 69.0, M, "1000292199: 27.5 px opening at 5.0 mm/px"),
    "inlet_lip_r": mm_claim("inlet_lip_r", 82.0, M, "1000292199: foremost line of the lip, 32 to 33 px across at 5.0 mm/px"),
    "inlet_bell_len": mm_claim("inlet_bell_len", 24.0, REC, "Lip to throat along the duct: a broad rounded edge, 1000292200 and -201"),
    "inlet_blend_top": mm_claim("inlet_blend_top", 190.0, REC, "Distance from the inlet's centre at which its lip has become the crown, 1000292201"),
    "inlet_blend_out": mm_claim("inlet_blend_out", 185.0, REC, "As inlet_blend_top, round the shoulder to the flank, 1000292200"),
    "inlet_blend_bottom": mm_claim("inlet_blend_bottom", 240.0, REC, "As inlet_blend_top, down to the chin: the longest, since the skin drops almost straight from the lip, 1000292200"),
    "inlet_blend_in": mm_claim("inlet_blend_in", 134.0, REC, "As inlet_blend_top, to the edge of the spinner's opening, 1000292201"),
    "inlet_duct_gap": mm_claim("inlet_duct_gap", 14.0, REC, "Duct's end ahead of the front baffle sheet"),
    "ramp_top_z": mm_claim("ramp_top_z", -2.0, M, "1000292199: the pale ramp's upper edge, 13 px above the throat's lowest point, taken at the duct's end"),
    "ramp_start_x": mm_claim("ramp_start_x", -10.0, REC, "Where the ramp leaves the throat, 1000292199"),
    "naca_tip_x": mm_claim("naca_tip_x", -204.0, M, f"{_FIT}: point of the flush triangular inlet on the port flank"),
    "naca_tip_z": mm_claim("naca_tip_z", -244.0, M, f"{_FIT}: -256 at the point, -230 at the opening; drawn level"),
    "naca_len": mm_claim("naca_len", 204.0, M, f"{_FIT}: point X -204, opening X -408"),
    "naca_h": mm_claim("naca_h", 122.0, M, "1000292200: 30 px tall at the opening, 4.1 mm/px"),
    "naca_ramp": scalar_claim("naca_ramp", 0.58, "", M, "1000292200: the dark opening takes up the last two fifths of the triangle"),
    "naca_depth": mm_claim("naca_depth", 30.0, REC, "Depth of the ramp where it meets the opening; no photograph shows it square on"),
    "plug_fwd_x": mm_claim("plug_fwd_x", -20.0, M, f"{_FIT}: small round plug on the port flank; its purpose is not known"),
    "plug_fwd_z": mm_claim("plug_fwd_z", -200.0, M, f"{_FIT}"),
    "plug_fwd_dia": mm_claim("plug_fwd_dia", 40.0, M, "1000292199: 8 px"),
    "plug_aft_x": mm_claim("plug_aft_x", -78.0, M, f"{_FIT}: larger round plug below it; its purpose is not known"),
    "plug_aft_z": mm_claim("plug_aft_z", -264.0, M, f"{_FIT}"),
    "plug_aft_dia": mm_claim("plug_aft_dia", 58.0, M, "1000292199: 12 px"),
    "exit_x_max": mm_claim("exit_x_max", -565.0, REC, "Notch for the nose strut and cooling air as in the Archer II's; 1000292201 shows its forward edge just ahead of the strut"),
    "exit_y_stbd": mm_claim("exit_y_stbd", -285.0, REC, "1000292201: the opening runs from the strut out past the tailpipe"),
    "exit_y_port": mm_claim("exit_y_port", 130.0, REC, "1000292200: the belly's outline is unbroken to port of the strut"),
}
# Outer skin: curves of the distance aft of the nose lip (mm, value), smoothed from the fit. The half-width of the
# last row is the firewall's in Piper's Fig. 6-3 (documented). crown_z, chin_z and n_lower were then refitted with the cameras held fixed to
# the outline in all three photographs, which puts the firewall's crown 50 mm below that figure's and its belly 84 mm below (research/03).
ARCHER3_COWL_CURVES: dict[str, tuple[tuple[float, float], ...]] = {
    "half_width": ((0.0, 178.0), (20.0, 194.0), (40.0, 246.0), (60.0, 328.0), (80.0, 382.0), (105.0, 414.0), (150.0, 440.0), (230.0, 466.0), (350.0, 494.0),
                   (600.0, 520.0), (984.0, 535.0)),
    "crown_z": ((0.0, 178.0), (25.0, 184.0), (60.0, 191.0), (100.0, 196.0), (150.0, 201.0), (230.0, 208.0), (350.0, 220.0),
                (600.0, 243.0), (984.0, 275.0)),
    "chin_z": ((0.0, -178.0), (25.0, -215.0), (60.0, -262.0), (100.0, -307.0), (150.0, -377.0), (230.0, -422.0), (350.0, -472.0),
               (600.0, -557.0), (984.0, -598.0)),
    "n_upper": ((0.0, 2.0), (100.0, 2.35), (300.0, 2.75), (984.0, 3.05)),
    "n_lower": ((0.0, 2.0), (100.0, 2.95), (300.0, 3.0), (984.0, 3.55)),
    "hood_h": ((0.0, 0.0), (984.0, 0.0)),
    "hood_half_y": ((0.0, 90.0), (200.0, 150.0), (984.0, 150.0)),
}
ARCHER3_COWL_LOFT_D: tuple[float, ...] = (0.0, 10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 78.0, 100.0, 125.0, 150.0, 185.0, 230.0, 285.0, 350.0, 430.0, 520.0,
                                          620.0, 740.0, 870.0, 984.0)
# Quarter-turn fasteners along the seam and down the firewall edge: measured where the photographs show them, the rest spaced on.
ARCHER3_SEAM_SCREWS_X: tuple[float, ...] = (-77.0, -225.0, -377.0, -530.0, -690.0, -850.0)
ARCHER3_FIREWALL_SCREWS_Z: tuple[float, ...] = (-160.0, -245.0, -325.0, -385.0)
# Paint of the photographed aircraft, (X, Z) of the lower edge of its cream, and stripes as (first X, z above it, height).
ARCHER3_CREAM_EDGE: tuple[tuple[float, float], ...] = ((120.0, -74.0), (0.0, -76.0), (-190.0, -84.0), (-458.0, -97.0), (-676.0, -114.0), (-1000.0, -140.0))
ARCHER3_STRIPES: dict[str, tuple[float, float, float]] = {"Maroon": (-174.0, 12.0, 9.0), "Gold": (-420.0, 27.0, 24.0)}  # xyz-ok: X, height above the edge and stripe height, not points

ARCHER3_PROPELLER: dict[str, Claim] = {
    "spinner_base_dia": mm_claim("spinner_base_dia", 340.0, M, "1000292199: 68 px at 5.0 mm/px"),
    "spinner_length": mm_claim("spinner_length", 400.0, M, f"{_FIT}: tip at X 471, base at X 71"),
    "spinner_exponent": scalar_claim("spinner_exponent", 0.70, "", M, "Straighter flanks and sharper point than the Archer II's, 1000292200 and -201"),
}

ARCHER3_EXHAUST: dict[str, Claim] = {
    "collector_y": mm_claim("collector_y", -176.0, REC, f"{_SIDE}: the pipe runs under the starboard cylinders' inboard ends"),
    "collector_z": mm_claim("collector_z", -372.0, REC, f"{_SIDE}: about 1.2 rocker covers below the exhaust flanges"),
    "collector_x_fwd": mm_claim("collector_x_fwd", -164.0, REC, f"{_SIDE}: closed end just ahead of cylinder 1's stack"),
    "collector_od": in_claim("collector_od", 2.50, REC, f"{_SIDE}: about 1.4 times a stack"),
    "tailpipe_od": in_claim("tailpipe_od", 2.75, REC, f"{_SIDE}: one pipe, sleeved over the collector behind cylinder 3's stack"),
    "tailpipe_exit_x": mm_claim("tailpipe_exit_x", -950.0, M, f"{_SIDE}: leaves under the firewall's starboard lower corner"),
    "tailpipe_exit_y": mm_claim("tailpipe_exit_y", -235.0, M, "1000292199 and -200: the pipe's end seen from both sides solves to X -867, Y -239, Z -601, residual 3 px"),
    "tailpipe_exit_z": mm_claim("tailpipe_exit_z", -600.0, M, f"As tailpipe_exit_y; {_SIDE}: falls about 20 degrees going aft and passes just under the firewall"),
    "firewall_gap": mm_claim("firewall_gap", 12.0, REC, f"{_SIDE}: the pipe passes the firewall's lower edge in the open; clearance round it"),
    "stack_step": mm_claim("stack_step", 26.0, REC, f"{_SIDE}: the stacks stand outboard of the intake pipes; 26 mm clears them"),
    "tailpipe_clamp_x": mm_claim("tailpipe_clamp_x", -420.0, REC, f"{_SIDE}"),
}

ARCHER3_INDUCTION: dict[str, Claim] = {
    "filter_box_dia": mm_claim("filter_box_dia", 135.0, REC, f"{_COOLER}: round dished box low on the port side, below the cooler"),
    "filter_box_inset": mm_claim("filter_box_inset", 34.0, REC, "Set in from the flank until the box clears the curve of the skin"),
    "filter_box_depth": mm_claim("filter_box_depth", 44.0, REC, f"{_COOLER}"),
    "hose_od": in_claim("hose_od", 2.00, REC, f"{_COOLER}: black hose leaving the box inboard"),
}

ARCHER3_BAFFLES: dict[str, Claim] = {
    "front_tray_z": mm_claim("front_tray_z", -84.0, REC, f"{_FRONT}: a low black tray ahead of each front cylinder, level with the lower edge of its fins; nothing stands above it"),
    "front_tray_lip": mm_claim("front_tray_lip", 18.0, REC, f"{_FRONT}"),
}

ARCHER3_OIL_COOLER: dict[str, Claim] = {
    "center_y": mm_claim("center_y", 318.0, REC, f"{_COOLER}: bolted to the back of the port rear baffle, behind cylinder 4"),
    "center_z": mm_claim("center_z", 12.0, REC, f"{_COOLER}: its top fitting is level with the top of the rocker cover"),
    "core_width": mm_claim("core_width", 150.0, REC, f"{_COOLER}: about as wide as a rocker cover is long"),
    "core_height": mm_claim("core_height", 146.0, REC, f"{_COOLER}, seven rows as the Archer II's 18622-00"),
    "core_depth": mm_claim("core_depth", 71.0, REC, f"{_COOLER}, as the Archer II's 18622-00"),
}

ALL_CLAIMS: dict[str, Claim] = {
    f"archer3.{name}.{k}": v
    for name, group in (("cowling", ARCHER3_COWLING), ("propeller", ARCHER3_PROPELLER), ("exhaust", ARCHER3_EXHAUST),
                        ("induction", ARCHER3_INDUCTION), ("baffles", ARCHER3_BAFFLES), ("oil_cooler", ARCHER3_OIL_COOLER))
    for k, v in group.items()
}
