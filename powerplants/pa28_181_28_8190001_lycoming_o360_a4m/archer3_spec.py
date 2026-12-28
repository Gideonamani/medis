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
_BAY = "Owner's photograph 1000292206, its camera solved from the engine (research/01 section 3), about 25 mm"
_COOLER = "Owner's photograph 1000292203 (Archer III, port rear, cowling off)"
_FRONT = "Owner's photograph 1000292205 (Archer III, from ahead, cowling off)"

_BARE = "Owner's photographs 1000292231 and -232 (bare cowling, standing on its aft edge)"
_IN_LOW = "Owner's photograph 1000292234 (lower half from inside)"
_IN_UP = "Owner's photograph 1000292235 (upper half from inside)"

ARCHER3_COWLING: dict[str, Claim] = {
    "split_nose_z": mm_claim("split_nose_z", 0.0, M, f"{_FIT}: the seam runs through the middle of both inlets"),
    "split_aft_z": mm_claim("split_aft_z", -75.0, M, f"{_FIT}: -63 at the firewall, drawn at the Archer II's seam height on the shared firewall"),
    "nose_opening_dia": mm_claim("nose_opening_dia", 330.0, DRV, "Opening behind the spinner: 5 mm round the 319 mm starter ring gear, hidden behind the spinner's skirt"),
    "inlet_x": mm_claim("inlet_x", 24.0, M, f"{_FIT}: centre of the lip at X 8, 15 with the nose moved 7 mm forward (#602); drawn 9 mm further forward to stand just proud of the nose"),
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
    "naca_tip_x": mm_claim("naca_tip_x", -118.0, M, f"{_BARE}: point of the flush triangular inlet on the port flank, X -113 and -121; paint hides its shallow start in 1000292200"),
    "naca_tip_z": mm_claim("naca_tip_z", -248.0, M, f"{_BARE}: opening from -183 to -318, point -264 to -317; drawn level"),
    "naca_len": mm_claim("naca_len", 288.0, M, f"{_BARE} and {_FIT}: ends at X -393 to -408"),
    "naca_h": mm_claim("naca_h", 128.0, M, "1000292200: 30 px tall at the opening, 4.1 mm/px"),
    "naca_ramp": scalar_claim("naca_ramp", 0.72, "", M, "1000292200: the dark opening is the last 82 mm"),
    "naca_depth": mm_claim("naca_depth", 30.0, REC, "Depth of the ramp where it meets the opening; no photograph shows it square on"),
    "plug_fwd_x": mm_claim("plug_fwd_x", -20.0, M, f"{_FIT}: small round screened inlet on the port flank"),
    "plug_fwd_z": mm_claim("plug_fwd_z", -200.0, M, f"{_FIT}"),
    "plug_fwd_dia": mm_claim("plug_fwd_dia", 40.0, M, "1000292199: 8 px"),
    "plug_aft_x": mm_claim("plug_aft_x", -78.0, M, f"{_FIT}: larger round screened inlet below it, with a hose stub inside (1000292234)"),
    "plug_aft_z": mm_claim("plug_aft_z", -264.0, M, f"{_FIT}"),
    "plug_aft_dia": mm_claim("plug_aft_dia", 58.0, M, "1000292199: 12 px"),
    "stub_len": mm_claim("stub_len", 55.0, REC, f"{_IN_LOW}: hose stub inside the larger screened inlet"),
    "oil_door_x": mm_claim("oil_door_x", -665.0, M, "Owner's photograph 1000292233, about 40 mm: X -606 to -728. The filler boss of the O-360-A4M model stands at -475; not reconciled"),
    "oil_door_y": mm_claim("oil_door_y", -178.0, M, "As oil_door_x: Y -114 to -242"),
    "oil_door_w": mm_claim("oil_door_w", 128.0, M, "As oil_door_y, hinge to round end"),
    "oil_door_h": mm_claim("oil_door_h", 122.0, M, "As oil_door_x, along the hinge"),
    "oil_door_hinge_deg": scalar_claim("oil_door_hinge_deg", 90.0, "deg", M, "1000292233 and -235: hinge inboard, round end outboard"),
    "slot_half_y": mm_claim("slot_half_y", 55.0, REC, f"{_IN_LOW}: strut slot, 60 px against arches of 140 px"),
    "arch_y_in": mm_claim("arch_y_in", 112.0, REC, f"{_IN_LOW} and 1000292231: arch each side of the slot, for cooling air and, to starboard, the tailpipe"),
    "arch_y_out": mm_claim("arch_y_out", 340.0, REC, "1000292231: 227 mm wide"),
    "arch_x": mm_claim("arch_x", -730.0, REC, "1000292231: top of the port arch at X -775 with the edge taken at -920; drawn between that and the same height above the leaning edge"),
    "drain_x": mm_claim("drain_x", -810.0, REC, "1000292231 and -232: oval hole low on the port flank, 27 and 84 mm ahead of an edge then taken at X -920; drawn 44 mm ahead of the leaning edge"),
    "drain_z": mm_claim("drain_z", -455.0, M, "As drain_x: Z -439 and -481"),
    "duct_y_in": mm_claim("duct_y_in", 236.0, REC, f"{_IN_UP}: rectangular duct behind each inlet, its inboard wall"),
    "duct_y_out": mm_claim("duct_y_out", 408.0, REC, f"{_IN_UP}: outboard wall"),
    "duct_top_z": mm_claim("duct_top_z", 128.0, REC, f"{_IN_UP}: roof, against the upper skin"),
    "rib_w": mm_claim("rib_w", 24.0, REC, f"{_IN_UP}: moulded stiffeners"),
    "rib_h": mm_claim("rib_h", 6.0, REC, f"{_IN_UP}"),
    "exit_x_max": mm_claim("exit_x_max", -565.0, REC, "Forward end of the strut slot: 1000292231 gives X -550 to -584"),
}
# Outer skin: curves of the distance aft of the nose lip (mm, value), smoothed from the fit. The half-width of the
# last row is the firewall's in Piper's Fig. 6-3 (documented). crown_z, chin_z and n_lower were then refitted with the cameras held fixed to
# the outline in all three photographs, which puts the firewall's crown 50 mm below that figure's and its belly 84 mm below (research/03).
ARCHER3_COWL_CURVES: dict[str, tuple[tuple[float, float], ...]] = {
    "half_width": ((0.0, 178.0), (20.0, 194.0), (40.0, 246.0), (60.0, 328.0), (80.0, 382.0), (105.0, 414.0), (150.0, 440.0), (230.0, 466.0), (350.0, 494.0),
                   (600.0, 520.0), (1021.0, 535.0)),
    "crown_z": ((0.0, 178.0), (25.0, 184.0), (60.0, 191.0), (100.0, 196.0), (150.0, 201.0), (230.0, 208.0), (350.0, 220.0),
                (600.0, 243.0), (991.0, 275.0), (1021.0, 277.0)),
    "chin_z": ((0.0, -178.0), (25.0, -215.0), (60.0, -262.0), (100.0, -307.0), (150.0, -377.0), (230.0, -422.0), (350.0, -472.0),
               (600.0, -557.0), (991.0, -598.0)),
    "n_upper": ((0.0, 2.0), (100.0, 2.35), (300.0, 2.75), (991.0, 3.05)),
    "n_lower": ((0.0, 2.0), (100.0, 2.95), (300.0, 3.0), (991.0, 3.55)),
    "hood_h": ((0.0, 0.0), (991.0, 0.0)),
    "hood_half_y": ((0.0, 90.0), (200.0, 150.0), (991.0, 150.0)),
}
# Hollows between the centre ridge and the bulge behind each inlet: (distance aft of the lip, |Y| of the floor, depth, half width).
# Paths measured on the bare cowling (1000292231 to -233, each photograph's camera solved from the inlets, seam and flank inlet;
# about 30 mm), depths and widths reconstructed from the same photographs. The upper pair fades out before the firewall; the lower
# pair draws in towards the strut and runs out through the aft edge.
# Where the photographs leave room, the hollows are held clear of the ignition leads above and the exhaust below.
ARCHER3_VALLEYS_UPPER: tuple[tuple[float, float, float, float], ...] = (
    (0.0, 232.0, 0.0, 70.0), (50.0, 234.0, 12.0, 72.0), (110.0, 234.0, 34.0, 72.0), (200.0, 232.0, 38.0, 74.0), (400.0, 245.0, 32.0, 82.0),
    (650.0, 270.0, 18.0, 110.0), (850.0, 288.0, 5.0, 125.0), (991.0, 292.0, 0.0, 130.0),
)
ARCHER3_VALLEYS_LOWER: tuple[tuple[float, float, float, float], ...] = (
    (0.0, 236.0, 0.0, 70.0), (50.0, 242.0, 10.0, 76.0), (110.0, 262.0, 26.0, 82.0), (180.0, 290.0, 17.0, 85.0), (260.0, 300.0, 20.0, 88.0),
    (400.0, 262.0, 32.0, 100.0), (650.0, 195.0, 32.0, 105.0), (800.0, 152.0, 28.0, 90.0), (991.0, 135.0, 26.0, 85.0),
)
ARCHER3_COWL_LOFT_D: tuple[float, ...] = (0.0, 10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 78.0, 100.0, 125.0, 150.0, 185.0, 230.0, 285.0, 350.0, 430.0, 520.0,
                                          620.0, 740.0, 870.0, 991.0, 1021.0)
# Quarter-turn fasteners along the seam and down the firewall edge: measured where the photographs show them, the rest spaced on.
ARCHER3_SEAM_SCREWS_X: tuple[float, ...] = (-77.0, -225.0, -377.0, -530.0, -690.0, -850.0)
ARCHER3_FIREWALL_SCREWS_Z: tuple[float, ...] = (-95.0, -170.0, -250.0, -330.0, -405.0)
# Paint of the photographed aircraft, (X, Z) of the lower edge of its cream, and stripes as (first X, z above it, height).
ARCHER3_CREAM_EDGE: tuple[tuple[float, float], ...] = ((120.0, -74.0), (0.0, -76.0), (-190.0, -84.0), (-458.0, -97.0), (-676.0, -114.0), (-1000.0, -140.0))
ARCHER3_STRIPES: dict[str, tuple[float, float, float]] = {"Maroon": (-174.0, 12.0, 9.0), "Gold": (-420.0, 27.0, 24.0)}  # xyz-ok: X, height above the edge and stripe height, not points

ARCHER3_PROPELLER: dict[str, Claim] = {
    "spinner_base_dia": mm_claim("spinner_base_dia", 340.0, M, "1000292199: 68 px at 5.0 mm/px"),
    "spinner_length": mm_claim("spinner_length", 400.0, M, f"{_FIT}: tip 400 mm ahead of the base"),
    "spinner_exponent": scalar_claim("spinner_exponent", 0.70, "", M, "Straighter flanks and sharper point than the Archer II's, 1000292200 and -201"),
}

# Two mufflers lie side by side across the aircraft under one flat shroud, each fed by one stack from either side; their outlets
# leave the starboard ends and join at a sprung flange, and one tailpipe hangs from the mount (761-898 Figs. 41 and 54).
ARCHER3_EXHAUST: dict[str, Claim] = {
    "muffler_fwd_x": mm_claim("muffler_fwd_x", -144.0, DRV, f"85477-002 (Fig. 41 item 5). {_BAY}: its starboard collar at X -170; drawn 26 mm forward to leave the rear one room ahead of the sump (X -309)"),
    "muffler_aft_x": mm_claim("muffler_aft_x", -246.0, M, f"85477-005 (Fig. 41 item 6). {_BAY}: its starboard collar at X -241"),
    "muffler_z": mm_claim("muffler_z", -318.0, M, f"{_BAY}: collars at Z -316 and -319"),
    "muffler_od": mm_claim("muffler_od", 100.0, REC, "Fits side by side between the nose and the sump; Fig. 41 draws the length about 3 times the shroud's height"),
    "muffler_len": mm_claim("muffler_len", 316.0, REC, "761-898 Fig. 41, against the stacks' flanges"),
    "shroud_gap": mm_claim("shroud_gap", 7.0, REC, "99568-004 top and 65543-002 bottom (761-898 Fig. 41 items 8 and 9): one flat jacket round both, Fig. 54"),
    "collar_dz": mm_claim("collar_dz", 23.0, REC, "Stack collar above, outlet below the muffler's axis: 1000292206 shows the joining pipe leaving under the stacks"),
    "outlet_od": in_claim("outlet_od", 2.0, M, f"{_BAY}: 55 mm"),
    "joint_x": mm_claim("joint_x", -383.0, M, f"{_BAY}: flange 690-091 with its springs (761-898 Fig. 41 item 10)"),
    "joint_y": mm_claim("joint_y", -190.0, REC, f"{_BAY}: depth assumed when reading joint_x"),
    "joint_z": mm_claim("joint_z", -388.0, REC, f"{_BAY}: about -419, raised to let the pipe clear the modelled lower cowl"),
    "tailpipe_od": in_claim("tailpipe_od", 2.75, M, f"85477-011. {_BAY}: 72 mm"),
    "tailpipe_exit_x": mm_claim("tailpipe_exit_x", -905.0, REC, "1000292199 and -200: the pipe's end solves to X -867, Y -239, Z -601; run on 38 mm along its axis so that it ends behind the leaning firewall's lower edge"),
    "tailpipe_exit_y": mm_claim("tailpipe_exit_y", -235.0, M, "As tailpipe_exit_x"),
    "tailpipe_exit_z": mm_claim("tailpipe_exit_z", -576.0, REC, "As tailpipe_exit_x; 25 mm higher, with the joint"),
    "firewall_gap": mm_claim("firewall_gap", 12.0, REC, f"{_SIDE}: the pipe passes the firewall's lower edge in the open; clearance round it"),
    "stack_step": mm_claim("stack_step", 26.0, REC, f"{_SIDE}: the stacks stand outboard of the intake pipes; 26 mm clears them"),
    "tailpipe_clamp_x": mm_claim("tailpipe_clamp_x", -778.0, M, f"{_BAY}: clamp 24791-006 at X -786 (761-898 Fig. 41 item 12), 8 mm ahead to clear the firewall's fittings"),
    "cold_hose_od": mm_claim("cold_hose_od", 56.0, REC, "63633-207 (761-898 Fig. 41 item 17, Fig. 54 item 30: air inlet), sized to the port flank's screened inlet"),
    "hot_hose_od": in_claim("hot_hose_od", 2.50, REC, "63633-208 (761-898 Fig. 41 item 21, Fig. 54 item 31: to the cabin-heat valve box)"),
}

# Where the exhaust's pipes and the hot-air hose bend, in mm (`reconstructed`): the stacks and outlets follow 1000292206 to
# about 25 mm and then clear the intake pipes, sump and induction hose; None takes the height of the muffler's collar.
ARCHER3_STACK_BENDS: dict[int, tuple[tuple[float, float, float | None], ...]] = {
    1: ((-137.0, -357.0, -205.0), (-144.0, -302.0, None)),  # xyz-ok: reconstructed, 1000292206
    2: ((-285.0, 357.0, -205.0), (-144.0, 292.0, None)),  # xyz-ok: reconstructed, 761-898 Fig. 41, round the sump and under the induction hose
    3: ((-300.0, -357.0, -205.0), (-246.0, -302.0, None)),  # xyz-ok: reconstructed, 1000292206
    4: ((-466.0, 357.0, -312.0), (-292.0, 292.0, -362.0), (-246.0, 262.0, None)),  # xyz-ok: reconstructed, 761-898 Fig. 41, round the sump and under the induction hose
}
ARCHER3_OUTLET_BENDS: dict[str, tuple[tuple[float, float, float], ...]] = {
    "fwd": ((-144.0, -214.0, -345.0), (-178.0, -240.0, -368.0), (-292.0, -216.0, -382.0)),  # xyz-ok: reconstructed, 1000292206
    "aft": ((-246.0, -196.0, -350.0), (-300.0, -213.0, -382.0)),  # xyz-ok: reconstructed, 1000292206
}
ARCHER3_HOT_HOSE_BENDS: tuple[tuple[float, float, float], ...] = ((-345.0, -209.0, -281.0), (-560.0, -205.0, -326.0))  # xyz-ok: reconstructed, 761-898 Fig. 54 for its ends; clears the stacks and mount, and is not the route in 1000292206
# The top shroud's hose collars, mouth and direction, `reconstructed` from 761-898 Fig. 41: the cold one looks forward and to
# port over the shroud's edge, the hot one lies along its roof, to starboard and aft.
ARCHER3_SHROUD_COLLARS: dict[str, tuple[tuple[float, float, float], tuple[float, float, float]]] = {
    "cold": ((-91.8, 126.3, -253.2), (0.62, 0.66, 0.42)),  # xyz-ok: reconstructed, 761-898 Fig. 41
    "hot": ((-225.2, -158.0, -234.5), (-0.5, -0.94, 0.0)),  # xyz-ok: reconstructed, 761-898 Fig. 41
}

ARCHER3_INDUCTION: dict[str, Claim] = {
    "filter_box_dia": mm_claim("filter_box_dia", 145.0, REC, f"{_IN_LOW}; {_COOLER}: round dished box low on the port side, below the cooler"),
    "filter_box_inset": mm_claim("filter_box_inset", 34.0, REC, f"{_IN_LOW}: middle of the box, which grows out of the flank"),
    "filter_box_depth": mm_claim("filter_box_depth", 44.0, REC, f"{_COOLER}"),
    "hose_od": in_claim("hose_od", 2.00, REC, f"{_COOLER}: black hose leaving the box inboard"),
}

ARCHER3_FIREWALL: dict[str, Claim] = {
    "pad_lower_z": mm_claim("pad_lower_z", -470.0, REC, f"{_BAY}: Z -512 to -545; held higher so that the mount's lower tube passes over the modelled tailpipe, which sits 25 mm high itself"),
}

ARCHER3_BAFFLES: dict[str, Claim] = {
    "front_tray_z": mm_claim("front_tray_z", -84.0, REC, f"{_FRONT}: a low black tray ahead of each front cylinder, level with the lower edge of its fins; nothing stands above it"),
    "front_tray_lip": mm_claim("front_tray_lip", 18.0, REC, f"{_FRONT}"),
}

ARCHER3_OIL_COOLER: dict[str, Claim] = {
    "center_y": mm_claim("center_y", 303.0, REC, f"{_COOLER}: inside the port side baffle, bolted to the back of the port rear baffle, behind cylinder 4"),
    "center_z": mm_claim("center_z", 12.0, REC, f"{_COOLER}: its top fitting is level with the top of the rocker cover"),
    "core_width": mm_claim("core_width", 140.0, REC, f"{_COOLER}: about as wide as a rocker cover is long"),
    "core_height": mm_claim("core_height", 146.0, REC, f"{_COOLER}, seven rows as the Archer II's 18622-00"),
    "core_depth": mm_claim("core_depth", 71.0, REC, f"{_COOLER}, as the Archer II's 18622-00"),
}

ALL_CLAIMS: dict[str, Claim] = {
    f"archer3.{name}.{k}": v
    for name, group in (("cowling", ARCHER3_COWLING), ("propeller", ARCHER3_PROPELLER), ("exhaust", ARCHER3_EXHAUST),
                        ("induction", ARCHER3_INDUCTION), ("firewall", ARCHER3_FIREWALL), ("baffles", ARCHER3_BAFFLES), ("oil_cooler", ARCHER3_OIL_COOLER))
    for k, v in group.items()
}
