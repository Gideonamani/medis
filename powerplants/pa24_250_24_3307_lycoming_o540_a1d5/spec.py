"""Evidence-tagged dimensions for Piper PA-24-250 Comanche (24-3081 to 24-3321, lookup 24-3307) + O-540-A1D5.

Every numerical parameter is an explicit `Claim` from `core.evidence` carrying its evidence status
(`documented`, `derived`, `measured`, `reconstructed`, `illustrative`, or `unresolved`) and exact
source locator pointing to Piper 752-464 (March 2009), Piper 753-516 (April 2009), FAA TCDS 1A15
Rev. 34, Parker LORD Rev. 9, Lycoming SSP-110-3, or calibrated photographic reconstructions from
`AWI_21497-38.jpg`, `PA-24-250_Installation_Reference_Photos_2026-12-28.pdf`, and
`PA-24-250_Loose_Part_Reference_Photos_2026-12-29.pdf`.

World coordinate convention (millimetres, Lycoming O-540-A1D5 engine frame):
  +X = Forward (toward bare crankshaft propeller flange face at X_PROP_FLANGE_FRONT = +51.0 mm)
  +Y = Port / Left (pilot's left; Cylinders #2, #4, #6)
  -Y = Starboard / Right (pilot's right; Cylinders #1, #3, #5)
  +Z = Up
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim, scalar_claim

D = EvidenceStatus.DOCUMENTED
DRV = EvidenceStatus.DERIVED
M = EvidenceStatus.MEASURED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE
UNR = EvidenceStatus.UNRESOLVED

_IPC5D = "Piper PA-24 IPC 752-464 (Mar 2009), Fig. 5D (Firewall & Systems extract pp. 1-8, front frame & mount fittings)"
_IPC5G = "Piper PA-24 IPC 752-464 (Mar 2009), Fig. 5G (Firewall & Systems extract pp. 9-15, firewall 23066-00 / 23066-02)"
_IPC24A = "Piper PA-24 IPC 752-464 (Mar 2009), Fig. 24A (Powerplant extract pp. 1-4, mount 21497-38 & shock mounts)"
_SM2 = "Piper PA-24 SM 753-516 (Apr 2009), Fig. 2-1 (Installation & Circuits extract p. 1, three-view)"
_SM7A7 = "Piper PA-24 SM 753-516 (Apr 2009), Fig. 7A-7 Sketch A (Installation & Circuits extract p. 13, shock mount stack)"
_PLACE = "powerplants/pa24_250_24_3307_lycoming_o540_a1d5/research/00_placement_and_validation.md (30 Dec 2026)"
_GROUND = "powerplants/pa24_250_24_3307_lycoming_o540_a1d5/research/00_groundwork.md (30 Dec 2026)"
_AWI = "AWI_21497-38.jpg (Piper 21497-38 engine mount photo scaled by O-540-A1D5 four-eye PnP solve)"
_INST_PH = "PA-24-250_Installation_Reference_Photos_2026-12-28.pdf (N6494P early mount shape & Barry 94110-01 ruler photo 10)"
_LOOSE_PH = "PA-24-250_Loose_Part_Reference_Photos_2026-12-29.pdf (early PA-24-250 bare firewall photos 7-9, shape only)"
_N8266P = "PA-24-250 - Later aircraft photo references/A2_N8266P & A3_N8266P (24-3519, O-540-A1D5 open bay)"
_LORD = "Parker LORD General Aviation Products Rev. 9, pp. 7 & 15 (J-3804-20 kit: 2x J-3049-35 + Y-6769-1-S)"
_LYC = "Lycoming SSP-110-3 p. 3 & families/lycoming_parallel_valve/mount_bracket.py (six-cylinder Type 1 mount bracket)"

PA24_AIRFRAME_DATUMS: dict[str, Claim] = {
    "firewall_sta_in": scalar_claim(
        "firewall_sta_in",
        49.0,
        "in",
        D,
        f"{_IPC5G} item 33 code C (p. 13): Firewall Assembly 23066-00 (Complete) Sta. 49",
    ),
    "firewall_to_crank_face_trial": mm_claim(
        "firewall_to_crank_face_trial",
        1120.0,
        REC,
        f"{_PLACE}: low-confidence trial distance from nominal FS 49 forward to bare crankshaft face "
        "X_PROP_FLANGE_FRONT (+51.0 mm), midpoint of B-4-2 (+10 in) and 1101915 (+11.5 in) proxy estimates; "
        "independent physical measurement remains unresolved (never use 47.5 in balance arm)",
    ),
    "trial_perturbation_x": mm_claim(
        "trial_perturbation_x",
        50.0,
        ILL,
        f"{_PLACE}: synthetic +/-50 mm longitudinal sensitivity perturbation (1,070 and 1,170 mm)",
    ),
    "trial_perturbation_deg": scalar_claim(
        "trial_perturbation_deg",
        1.0,
        "deg",
        ILL,
        f"{_PLACE}: synthetic +/-1 deg independent pitch and yaw perturbation about firewall intersection",
    ),
    "thrust_pitch_deg": scalar_claim(
        "thrust_pitch_deg",
        0.0,
        "deg",
        UNR,
        f"{_PLACE}: thrust-line pitch angle relative to fuselage reference axis is unresolved; assumed 0 deg for trial",
    ),
    "thrust_yaw_deg": scalar_claim(
        "thrust_yaw_deg",
        3.2,
        "deg",
        REC,
        f"scripts/solve_pa24_mount_cameras.py 4-photo free-focal-length solve ({_AWI}, {_N8266P} A2/A3, N8351P photo 26 arrangement, checked against N8266P A1 spinner offset): "
        "+3.2 deg right thrust of engine nose relative to airframe centerline (range +2.8 to +3.8 deg; AWI +3.36 deg, photo 26 +3.37 deg, A2+A3+AWI +3.33 deg, A2+A3+26 +3.13 deg, 4-photo joint +3.10 deg)",
    ),
    "thrust_offset_y": mm_claim(
        "thrust_offset_y",
        -48.0,
        REC,
        f"scripts/solve_pa24_mount_cameras.py 4-photo free-focal-length solve ({_AWI}, {_N8266P} A2/A3, N8351P photo 26 arrangement, checked against N8266P A1 spinner offset): "
        "FS 49 airframe origin lies 48.0 mm starboard (-Y) of engine centerline so right-yawed thrust line passes ~15-23 mm starboard of fuselage centerline at spinner (range -52.9 to -44.5 mm; AWI -46.8 mm, photo 26 -52.7 mm, A2+A3+AWI -44.5 mm, 4-photo joint -51.4 mm)",
    ),
    "thrust_offset_z": mm_claim(
        "thrust_offset_z",
        0.0,
        UNR,
        f"{_PLACE}: vertical thrust-line offset relative to firewall datum is unresolved; assumed 0 mm for trial",
    ),
}

PA24_FIREWALL: dict[str, Claim] = {
    "half_width_max": mm_claim(
        "half_width_max",
        545.0,
        M,
        f"{_SM2} plan & front views (150 in tailplane & 117.5 in gear track scale: ~1,100 mm fuselage width at STA 49 inside cowl flange)",
    ),
    "top_z": mm_claim(
        "top_z",
        355.0,
        M,
        f"{_SM2} front & side views (firewall crown arch at STA 49 above thrust line)",
    ),
    "bottom_z": mm_claim(
        "bottom_z",
        -565.0,
        M,
        f"{_SM2} side view at STA 49 (78-5/8 in wheelbase scale: ~-571 mm below thrust line) & front view; clears lowered 20503-00/-01 fittings at Z = -495 mm",
    ),
    "cheek_z": mm_claim(
        "cheek_z",
        63.0,
        REC,
        f"{_LOOSE_PH} photos 7-9, {_N8266P} A2/A3 & scripts/solve_pa24_mount_cameras.py: maximum cheek width shoulder aligned with lowered horizontal crossbeam 22259-07 (solved +49.2 to +64.7 mm)",
    ),
    "lower_corner_y": mm_claim(
        "lower_corner_y",
        488.0,
        REC,
        f"{_IPC5G} item 33, {_SM2} front view, {_LOOSE_PH} photos 7 & 9 & {_AWI}: smooth inward-curving lower firewall cheek half-width at lower_fitting_z (-495 mm), clearing 20503-00/-01 fittings (Y = +/-450 mm) inside the 18 mm perimeter flange",
    ),
    "sheet_t": mm_claim(
        "sheet_t",
        2.0,
        ILL,
        f"{_IPC5G} item 34 code E (panel 23066-02): watertight CAD stainless-steel sheet thickness (actual gauge thinner)",
    ),
    "step_aft_depth": mm_claim(
        "step_aft_depth",
        14.0,
        REC,
        f"{_LOOSE_PH} photos 7-9 & {_INST_PH} photo 8: recessed lower panel step aft of nominal FS 49 plane, "
        "reconciled with documented AN6-24A / AN6-22A grip closure across fittings and mount sleeves",
    ),
    "flange_depth": mm_claim(
        "flange_depth",
        24.0,
        REC,
        f"{_IPC5G} & {_LOOSE_PH} photo 9: aft-turned perimeter cowl-seal flange lip around firewall edge",
    ),
    "flange_width": mm_claim(
        "flange_width",
        18.0,
        REC,
        f"{_IPC5G} & {_LOOSE_PH} photo 9: perimeter cowl-seal flange radial lip width",
    ),
    "crossbeam_z": mm_claim(
        "crossbeam_z",
        63.0,
        REC,
        f"{_IPC5G} item 37 (channel 22259-07), {_LOOSE_PH} photo 7, {_N8266P} & scripts/solve_pa24_mount_cameras.py "
        "(A2 solved +49.2 to +62.9 mm, A3 solved +58.0 to +64.7 mm; combined range +49.2 to +64.7 mm, directly above upper corner fittings)",
    ),
    "crossbeam_h": mm_claim(
        "crossbeam_h",
        36.0,
        REC,
        f"{_IPC5G} item 37 (22259-07), {_LOOSE_PH} photo 7 & {_N8266P}: horizontal crossbeam web height (Z = +45 to +81 mm, just above upper fitting pad top at +44 mm)",
    ),
    "crossbeam_depth": mm_claim(
        "crossbeam_depth",
        24.0,
        REC,
        f"{_IPC5G} item 37 (22259-07) & {_LOOSE_PH} photo 7: horizontal crossbeam forward channel projection",
    ),
    "wheel_well_half_w": mm_claim(
        "wheel_well_half_w",
        152.0,
        REC,
        f"{_IPC5D} item 32 (20567-07), {_IPC5G} items 35/36 (22259-05/-08) & {_LOOSE_PH} photo 9: central nose wheel well half-width",
    ),
    "wheel_well_top_z": mm_claim(
        "wheel_well_top_z",
        -115.0,
        REC,
        f"{_IPC5G} item 40 (20567-03) & {_LOOSE_PH} photos 7 & 9: top arch height of central nose wheel well cutout",
    ),
    "wheel_well_depth": mm_claim(
        "wheel_well_depth",
        210.0,
        REC,
        f"{_IPC5D} item 32 (20567-07) & {_LOOSE_PH} photo 9: aft-recessed nose wheel tunnel cover depth behind FS 49",
    ),
    "wheel_well_wall_t": mm_claim(
        "wheel_well_wall_t",
        2.5,
        ILL,
        f"{_IPC5D} item 32 (20567-07) & {_IPC5G} items 35/36/40: sheet-metal wheel-well cover & framing angle wall thickness",
    ),
    "upper_fitting_y": mm_claim(
        "upper_fitting_y",
        475.0,
        REC,
        f"{_IPC5D} item 30 (20493-00/-01) & scripts/solve_pa24_mount_cameras.py "
        "(A2 457.6 to 522.0 mm, A3 437.4 to 485.8 mm, AWI 461.0 to 486.3 mm; combined range 437.4 to 522.0 mm); exact coords unresolved",
    ),
    "upper_fitting_z": mm_claim(
        "upper_fitting_z",
        20.0,
        REC,
        f"{_IPC5D} item 30 (20493-00/-01) & scripts/solve_pa24_mount_cameras.py "
        "(A2 +5.4 to +18.0 mm, A3 +18.9 to +24.5 mm, AWI +17.1 to +41.1 mm; combined range +5.4 to +41.1 mm, immediately below crossbeam 22259-07); exact coords unresolved",
    ),
    "lower_fitting_y": mm_claim(
        "lower_fitting_y",
        450.0,
        REC,
        f"{_IPC5D} item 31 (20503-00/-01) & scripts/solve_pa24_mount_cameras.py "
        "(AWI solved range 446.6 to 454.4 mm); exact coords unresolved",
    ),
    "lower_fitting_z": mm_claim(
        "lower_fitting_z",
        -495.0,
        REC,
        f"{_IPC5D} item 31 (20503-00/-01) & scripts/solve_pa24_mount_cameras.py "
        "(AWI solved range -500.4 to -485.7 mm); exact coords unresolved",
    ),
    "center_fitting_z": mm_claim(
        "center_fitting_z",
        210.0,
        REC,
        f"{_IPC24A} item 11 (AN4-22A) & scripts/solve_pa24_mount_cameras.py "
        "(AWI solved range +205.5 to +223.1 mm); top-center 5th mount attach point on upper firewall; exact coords unresolved",
    ),
    "fitting_pad_w": mm_claim(
        "fitting_pad_w",
        48.0,
        REC,
        f"{_IPC5D} items 30/31 (20493-00/-01, 20503-00/-01) & {_LOOSE_PH} photo 7: corner mount attach fitting flange width",
    ),
    "upper_fitting_protrusion": mm_claim(
        "upper_fitting_protrusion",
        11.0,
        REC,
        f"{_IPC5D} item 30 (20493-00/-01) & {_IPC24A} item 10 (AN6-24A grip closure): forward pad stand-off ahead of nominal FS 49 plane",
    ),
    "lower_fitting_protrusion": mm_claim(
        "lower_fitting_protrusion",
        6.65,
        REC,
        f"{_IPC5D} item 31 (20503-00/-01) & {_IPC24A} item 2 (AN6-22A grip closure): forward pad stand-off ahead of nominal FS 49 plane",
    ),
    "center_fitting_protrusion": mm_claim(
        "center_fitting_protrusion",
        18.0,
        REC,
        f"{_IPC24A} item 11 (AN4-22A grip closure) & {_LOOSE_PH} photo 7: top-center 5th mount bracket stand-off ahead of FS 49",
    ),
    "corner_bolt_dia": in_claim(
        "corner_bolt_dia",
        0.375,
        D,
        f"{_IPC24A} items 2 (AN6-22A, qty 2) & 10 (AN6-24A, qty 2): 3/8-24 engine mount firewall corner bolts",
    ),
    "upper_corner_bolt_len": in_claim(
        "upper_corner_bolt_len",
        2.59375,
        D,
        f"{_IPC24A} item 10 (AN6-24A, qty 2) & AN6/NASM6 standard: 2-19/32 in (65.881 mm) nominal under-head length (1-15/16 in grip)",
    ),
    "lower_corner_bolt_len": in_claim(
        "lower_corner_bolt_len",
        2.34375,
        D,
        f"{_IPC24A} item 2 (AN6-22A, qty 2) & AN6/NASM6 standard: 2-11/32 in (59.531 mm) nominal under-head length (1-11/16 in grip)",
    ),
    "corner_bolt_head_af": in_claim(
        "corner_bolt_head_af",
        0.5625,
        D,
        f"{_IPC24A} items 2/10 & AN6/NASM6 standard: 9/16 in hex head across flats",
    ),
    "corner_bolt_head_h": in_claim(
        "corner_bolt_head_h",
        0.234375,
        D,
        f"{_IPC24A} items 2/10 & AN6/NASM6 standard: 15/64 in hex head height",
    ),
    "corner_nut_af": in_claim(
        "corner_nut_af",
        0.5625,
        D,
        f"{_IPC24A} item 3 (AN365-624, qty 4) & MS20365/MS21044N6 standard: 9/16 in across flats",
    ),
    "corner_nut_h": in_claim(
        "corner_nut_h",
        0.453,
        D,
        f"{_IPC24A} item 3 (AN365-624, qty 4) & MS20365 standard: 0.453 in self-locking nut height",
    ),
    "center_bolt_dia": in_claim(
        "center_bolt_dia",
        0.250,
        D,
        f"{_IPC24A} item 11 (AN4-22A, Piper 400 015, qty 1, 24-2299 and up; note IPC col alignment with Code C AN4-21A): 1/4-28 top-center mount bolt",
    ),
    "center_bolt_len": in_claim(
        "center_bolt_len",
        2.28125,
        D,
        f"{_IPC24A} item 11 (AN4-22A) & AN4/NASM4 standard: 2-9/32 in (57.944 mm) nominal under-head length (1-13/16 in grip)",
    ),
    "center_bolt_head_af": in_claim(
        "center_bolt_head_af",
        0.4375,
        D,
        f"{_IPC24A} item 11 & AN4/NASM4 standard: 7/16 in hex head across flats",
    ),
    "center_bolt_head_h": in_claim(
        "center_bolt_head_h",
        0.15625,
        D,
        f"{_IPC24A} item 11 & AN4/NASM4 standard: 5/32 in hex head height",
    ),
    "center_washer_od": in_claim(
        "center_washer_od",
        0.500,
        D,
        f"{_IPC24A} items 5 (AN960-416) & 6 (AN960-416L) & AN960 standard: 1/2 in flat washer OD",
    ),
    "center_washer_std_t": in_claim(
        "center_washer_std_t",
        0.063,
        D,
        f"{_IPC24A} item 5 (AN960-416) & AN960 standard: 0.063 in regular washer thickness",
    ),
    "center_washer_light_t": in_claim(
        "center_washer_light_t",
        0.032,
        D,
        f"{_IPC24A} item 6 (AN960-416L) & AN960 standard: 0.032 in light washer thickness",
    ),
    "center_nut_af": in_claim(
        "center_nut_af",
        0.4375,
        D,
        f"{_IPC24A} item 7 (AN365-428 / IPC print AN365-416L, Piper 404 888): 7/16 in across flats",
    ),
    "center_nut_h": in_claim(
        "center_nut_h",
        0.312,
        D,
        f"{_IPC24A} item 7 (AN365-428 / MS20365-428): 0.312 in self-locking nut height",
    ),
    "upper_opening_y": mm_claim(
        "upper_opening_y",
        385.0,
        REC,
        f"{_IPC5G} item 44 area & {_LOOSE_PH} photo 7: outboard upper firewall duct/pass-through opening |Y|",
    ),
    "upper_opening_z": mm_claim(
        "upper_opening_z",
        -40.0,
        REC,
        f"{_IPC5G} & {_LOOSE_PH} photo 7: outboard mid-panel circular pass-through opening Z",
    ),
    "upper_opening_dia": mm_claim(
        "upper_opening_dia",
        76.2,
        REC,
        f"{_IPC5G} & {_GROUND} (Fig. 13B-8 3 in ID cabin-air inlet opening)",
    ),
    "lower_duct_y": mm_claim(
        "lower_duct_y",
        365.0,
        REC,
        f"{_LOOSE_PH} photos 7-9 & {_N8266P} A2/A3: lower-corner heater/defroster duct opening |Y|",
    ),
    "lower_duct_z": mm_claim(
        "lower_duct_z",
        -415.0,
        REC,
        f"{_LOOSE_PH} photos 7-9 & {_N8266P} A2/A3: lower-corner heater/defroster duct opening Z",
    ),
    "lower_duct_size": mm_claim(
        "lower_duct_size",
        64.0,
        REC,
        f"{_LOOSE_PH} photos 7-9: rectangular/round lower firewall duct cutout width/height",
    ),
    "steering_opening_y": mm_claim(
        "steering_opening_y",
        215.0,
        REC,
        f"{_LOOSE_PH} photo 8 & {_INST_PH} photo 8: inboard lower pass-through opening (steering/controls boot) |Y|",
    ),
    "steering_opening_z": mm_claim(
        "steering_opening_z",
        -290.0,
        REC,
        f"{_LOOSE_PH} photo 8 & {_INST_PH} photo 8: inboard lower pass-through opening Z",
    ),
    "steering_opening_dia": mm_claim(
        "steering_opening_dia",
        52.0,
        REC,
        f"{_LOOSE_PH} photo 8 & {_INST_PH} photo 8: inboard lower pass-through boot bore diameter",
    ),
}

PA24_ENGINE_MOUNT: dict[str, Claim] = {
    "mount_cant_deg": scalar_claim(
        "mount_cant_deg",
        31.0,
        "deg",
        D,
        f"{_LYC}: Type 1 six-cylinder dynafocal engine mount cant angle (31 deg)",
    ),
    "ring_plate_od": mm_claim(
        "ring_plate_od",
        62.0,
        REC,
        f"{_SM7A7}, {_INST_PH} photo 9 & {_AWI}: canted circular engine-mount boss plate OD (~2.8x main tube OD, matching 64 mm J-3049-35 elastomer)",
    ),
    "ring_plate_t": mm_claim(
        "ring_plate_t",
        8.0,
        REC,
        f"{_SM7A7} & {_IPC24A} item 14 (AN7-27 bolt stackup closure): boss flange thickness",
    ),
    "ring_cup_od": mm_claim(
        "ring_cup_od",
        46.0,
        REC,
        f"{_SM7A7} & {_INST_PH} photo 9: tubular steel socket welded aft of boss plate shrouding AN7-27 hex head",
    ),
    "ring_cup_len": mm_claim(
        "ring_cup_len",
        26.0,
        REC,
        f"{_SM7A7}: axial depth of tubular bolt-head shroud behind boss plate",
    ),
    "ring_bolt_hole_dia": mm_claim(
        "ring_bolt_hole_dia",
        11.5,
        DRV,
        f"{_IPC24A} item 14 (AN7-27, 7/16 in = 11.11 mm shank + 0.39 mm diametral clearance)",
    ),
    "main_tube_od": in_claim(
        "main_tube_od",
        0.875,
        REC,
        f"{_AWI} & {_INST_PH} photos 5-9: primary 4130 chromoly load-carrying mount struts (~7/8 in OD)",
    ),
    "brace_tube_od": in_claim(
        "brace_tube_od",
        0.750,
        REC,
        f"{_AWI} & {_INST_PH} photos 5-9: front box frame & secondary triangulation tubes (~3/4 in OD)",
    ),
    "v_brace_tube_od": in_claim(
        "v_brace_tube_od",
        0.625,
        REC,
        f"{_AWI} & {_INST_PH} photo 6: top-center V-brace tubes to 5th firewall bolt (~5/8 in OD)",
    ),
    "foot_sleeve_od": mm_claim(
        "foot_sleeve_od",
        30.0,
        REC,
        f"{_AWI} & {_INST_PH} photo 6: welded firewall corner attach sleeves for AN6 bolts",
    ),
    "upper_foot_sleeve_len": mm_claim(
        "upper_foot_sleeve_len",
        24.0,
        REC,
        f"{_IPC24A} item 10 (AN6-24A 2-19/32 in UHL / 1-15/16 in grip closure) & {_AWI}: upper corner attach sleeve length forward of 20493-00/-01 pad",
    ),
    "lower_foot_sleeve_len": mm_claim(
        "lower_foot_sleeve_len",
        22.0,
        REC,
        f"{_IPC24A} item 2 (AN6-22A 2-11/32 in UHL / 1-11/16 in grip closure) & {_AWI}: lower corner attach sleeve length forward of 20503-00/-01 pad",
    ),
    "center_sleeve_od": mm_claim(
        "center_sleeve_od",
        20.0,
        REC,
        f"{_IPC24A} item 11 (AN4-22A) & {_AWI}: top-center V-brace attach sleeve OD",
    ),
    "center_sleeve_len": mm_claim(
        "center_sleeve_len",
        25.0,
        REC,
        f"{_IPC24A} item 11 (AN4-22A 2-9/32 in UHL / 1-13/16 in grip closure) & {_AWI}: top-center V-brace attach sleeve length",
    ),
    "trunnion_x_local": mm_claim(
        "trunnion_x_local",
        334.0,
        REC,
        f"{_AWI} & {_INST_PH} photo 8: nose gear trunnion bushing 17164-04 axial station forward of FS 49 (X = -735 mm at 1,120 mm trial)",
    ),
    "trunnion_y": mm_claim(
        "trunnion_y",
        188.0,
        REC,
        f"{_AWI} & scripts/solve_pa24_mount_cameras.py (solved range 187.4 to 189.9 mm at x_local = 334 mm, |yc| < 2 mm) & {_INST_PH} photo 8",
    ),
    "trunnion_z": mm_claim(
        "trunnion_z",
        -357.0,
        REC,
        f"{_AWI} & scripts/solve_pa24_mount_cameras.py (solved range -359.0 to -355.7 mm at x_local = 334 mm) & {_INST_PH} photo 8",
    ),
    "trunnion_od": mm_claim(
        "trunnion_od",
        36.0,
        REC,
        f"{_IPC24A} item 1b (17164-04 shouldered nose gear mounting bushing, qty 2) & {_AWI}",
    ),
    "trunnion_id": mm_claim(
        "trunnion_id",
        16.0,
        REC,
        f"{_IPC24A} item 1b (17164-04) & {_INST_PH} photo 8: nose gear pivot bore diameter",
    ),
    "trunnion_len": mm_claim(
        "trunnion_len",
        42.0,
        REC,
        f"{_IPC24A} item 1b (17164-04) & {_AWI}: nose gear trunnion sleeve lateral length",
    ),
    "drag_lug_x_local": mm_claim(
        "drag_lug_x_local",
        40.0,
        REC,
        f"{_AWI}, {_IPC24A} item 1a (20803-00) & {_INST_PH} photo 8: nose gear drag-link clevis near firewall wheel-well cutout plane (~20 to 60 mm forward of FS 49)",
    ),
    "drag_lug_y": mm_claim(
        "drag_lug_y",
        143.0,
        REC,
        f"{_AWI} & scripts/solve_pa24_mount_cameras.py (solved range 141.9 to 143.7 mm at x_local = 40 mm, |yc| < 1 mm; inboard of 152 mm wheel well half-width)",
    ),
    "drag_lug_z": mm_claim(
        "drag_lug_z",
        -512.0,
        REC,
        f"{_AWI} & scripts/solve_pa24_mount_cameras.py (solved range -517.9 to -507.9 mm at x_local = 40 mm) & {_INST_PH} photo 8",
    ),
    "drag_lug_od": mm_claim(
        "drag_lug_od",
        32.0,
        REC,
        f"{_IPC24A} item 1a (20803-00 shouldered nose gear drag link mounting bushing, qty 2) & {_AWI}",
    ),
    "drag_lug_id": mm_claim(
        "drag_lug_id",
        12.7,
        REC,
        f"{_IPC24A} item 1a (20803-00): drag-link clevis pivot bore (~1/2 in)",
    ),
    "drag_lug_cheek_t": mm_claim(
        "drag_lug_cheek_t",
        5.0,
        ILL,
        f"{_AWI} & {_INST_PH} photo 5: welded steel clevis ear plate thickness",
    ),
    "drag_lug_gap": mm_claim(
        "drag_lug_gap",
        20.0,
        REC,
        f"{_AWI} & {_INST_PH} photo 5: inner fork spacing between clevis ears for nose gear drag link",
    ),
    "center_retract_boss_od": mm_claim(
        "center_retract_boss_od",
        46.0,
        REC,
        f"{_AWI} & {_INST_PH} photo 8: central boss/bracket welded at midpoint of lower horizontal cross-tube",
    ),
    "rh_brace_plate_t": mm_claim(
        "rh_brace_plate_t",
        4.0,
        ILL,
        f"{_AWI}: welded flat two-hole bracket strap bridging right outer lower leg and right drag-link leg",
    ),
}

PA24_SHOCK_MOUNTS: dict[str, Claim] = {
    "bracket_eye_t": mm_claim(
        "bracket_eye_t",
        15.0,
        REC,
        f"{_LYC}: EYE_THICKNESS = 15.0 mm of 12A19770 / 70456 engine mount bracket",
    ),
    "bracket_eye_bore": mm_claim(
        "bracket_eye_bore",
        38.5,
        REC,
        f"{_LYC}: BORE = 38.5 mm of 12A19770 / 70456 engine mount bracket",
    ),
    "rubber_od": mm_claim(
        "rubber_od",
        64.0,
        REC,
        f"{_SM7A7} & {_INST_PH} photo 10 (Barry 94110-01 nut-scaled ~64-72 mm; catalog J-3049-35 OD unresolved, "
        "sized to 64.0 mm matching 62 mm mount boss plate and clearing untouched 12A19770 bracket ribs and forward studs)",
    ),
    "rubber_loaded_t": mm_claim(
        "rubber_loaded_t",
        17.0,
        REC,
        f"{_GROUND} & {_LORD} (unloaded min 0.71 in = 18.0 mm; loaded height unresolved, modelled at 17.0 mm outside eye per AN7-27 closure)",
    ),
    "rubber_neck_od": mm_claim(
        "rubber_neck_od",
        38.0,
        DRV,
        f"{_LYC} (38.5 mm eye bore minus 0.5 mm diametral clearance for J-3049-35 centering neck per {_SM7A7})",
    ),
    "rubber_neck_len": mm_claim(
        "rubber_neck_len",
        7.3,
        DRV,
        f"{_LYC} (half of 15.0 mm bracket eye thickness minus 0.2 mm central gap so forward and aft rubber halves do not overlap)",
    ),
    "rubber_endplate_t": mm_claim(
        "rubber_endplate_t",
        2.5,
        REC,
        f"{_SM7A7} & {_INST_PH} photo 10: bonded outer steel washer face on each J-3049-35 half",
    ),
    "spacer_od": mm_claim(
        "spacer_od",
        24.0,
        REC,
        f"{_LORD} (Y-6769-1-S spacer sleeve) & {_SM7A7} item 23: steel sleeve OD inside rubber bore",
    ),
    "spacer_id": mm_claim(
        "spacer_id",
        11.5,
        DRV,
        f"{_IPC24A} item 14 (AN7-27 7/16 in = 11.11 mm bolt + 0.39 mm diametral clearance)",
    ),
    "spacer_len": mm_claim(
        "spacer_len",
        48.8,
        DRV,
        f"{_SM7A7} item 23 (Y-6769-1-S): clamped length between mount boss face and forward washer (15.0 + 2*17.0 - 0.2 mm clearance)",
    ),
    "bolt_dia": in_claim(
        "bolt_dia",
        0.4375,
        D,
        f"{_IPC24A} item 14 (AN7-27, qty 4): 7/16-20 shock mount through-bolt",
    ),
    "bolt_len": in_claim(
        "bolt_len",
        2.96875,
        D,
        f"{_IPC24A} item 14 (AN7-27) & AN7/NASM7 standard: 2-31/32 in (75.406 mm) nominal under-head length (2-5/16 in grip)",
    ),
    "bolt_head_af": in_claim(
        "bolt_head_af",
        0.625,
        D,
        f"{_IPC24A} item 14 (AN7 standard 5/8 in hex head across flats)",
    ),
    "bolt_head_h": in_claim(
        "bolt_head_h",
        0.281,
        D,
        f"{_IPC24A} item 14 (AN7 standard hex head height)",
    ),
    "washer_od": in_claim(
        "washer_od",
        0.750,
        D,
        f"{_IPC24A} item 15 (AN960-716, qty 12 = 3 per mount): 7/16 in flat washer OD",
    ),
    "washer_id": in_claim(
        "washer_id",
        0.453,
        D,
        f"{_IPC24A} item 15 (AN960-716 standard 0.453 in ID)",
    ),
    "washer_t": in_claim(
        "washer_t",
        0.063,
        D,
        f"{_IPC24A} item 15 (AN960-716 standard 0.063 in thickness; 3 separate washers per mount)",
    ),
    "nut_af": in_claim(
        "nut_af",
        0.6875,
        D,
        f"{_IPC24A} item 16 (AN310-7, qty 4): 7/16-20 castle nut across flats (11/16 in)",
    ),
    "nut_h": in_claim(
        "nut_h",
        0.453,
        D,
        f"{_IPC24A} item 16 (AN310-7, qty 4) & AN310 standard: 0.453 in (11.506 mm) total castle nut height",
    ),
    "nut_slot_w": in_claim(
        "nut_slot_w",
        0.125,
        D,
        f"{_IPC24A} item 16 (AN310-7) & AN310 standard: 1/8 in (3.175 mm) castellation slot width",
    ),
    "nut_slot_depth": in_claim(
        "nut_slot_depth",
        0.156,
        D,
        f"{_IPC24A} item 16 (AN310-7) & AN310 standard: 5/32 in (3.962 mm) castellation slot depth",
    ),
    "cotter_pin_dia": in_claim(
        "cotter_pin_dia",
        0.09375,
        D,
        f"{_IPC24A} item 17 (AN380-3-3 / MS24665-283, Piper 424 059, qty 4): 3/32 in (2.381 mm) nominal cotter pin diameter",
    ),
    "cotter_pin_len": in_claim(
        "cotter_pin_len",
        0.750,
        D,
        f"{_IPC24A} item 17 (AN380-3-3 / MS24665-283, Piper 424 059, qty 4): 3/4 in (19.05 mm) nominal cotter pin length",
    ),
}

_IPC25 = "Piper PA-24 IPC 752-464 (Mar 2009), Fig. 25 (Powerplant extract pp. 5-9, five-piece cowling 22039-03 / SK928-11,-12,-13 / 22857-02)"
_IPC13B = "Piper PA-24 IPC 752-464 (Mar 2009), Fig. 13B items 1-3 (cabin fresh-air inlet scoops 21933-00 & tubes 21932-00)"
_SM7A3 = "Piper PA-24 SM 753-516 (Apr 2009), para 7A-17 & Fig. 7A-3 (Installation & Circuits extract pp. 8-9, Hartzell propeller & spinner)"
_TCDS = "FAA TCDS 1A15 Rev. 34 item 3(a) (PA-24-250 Hartzell HC-A2VK-1 / V8433N-7 diameter 76 to 77-7/16 in)"
_COWL_V2 = "PA24_3357_Cowling_References_v2.pdf (N8107P 24-3357 removed 5-piece cowling & D-EHHO 24-3211 closed cowling)"
_N8266P_EXT = "PA-24-250 - Later aircraft photo references/A1, A4, A5, A6 (N8266P 24-3519 O-540-A1D5 exterior)"
_N8217P = "PA-24-250 - Later aircraft photo references/01, 02, 07 (N8217P front quarter & nose gear door)"

PA24_PROPELLER: dict[str, Claim] = {
    "prop_diameter": in_claim(
        "prop_diameter",
        77.0,
        D,
        f"{_TCDS} & {_IPC24A} p. 3: Hartzell HC-A2VK-1 hub with V8433N-7 blades (documented 76 to 77-7/16 in; modelled at 77.0 in = 1,955.8 mm)",
    ),
    "bolt_circle": in_claim(
        "bolt_circle",
        4.75,
        D,
        "Lycoming SI-1098Q & engines/lycoming_o540_a1d5/interfaces.py PROP_FLANGE_BUSHINGS (6x 1/2-20 on 4.75 in BC)",
    ),
    "ring_support_land_t": mm_claim(
        "ring_support_land_t",
        8.0,
        D,
        "O-540-A1D5 Starting__LW-16064_Starter_Ring_Support forward face (+59.0 mm) minus X_PROP_FLANGE_FRONT (+51.0 mm)",
    ),
    "hub_shim_t": mm_claim(
        "hub_shim_t",
        2.0,
        REC,
        f"{_SM7A3} item 11 (Hartzell B-1322 shim between starter ring support and hub): separate propeller-seat claim; exact shim thickness unresolved (range 1.0 to 3.2 mm); 1,120 mm firewall distance remains measured to bare crankshaft face",
    ),
    "hub_flange_od": mm_claim(
        "hub_flange_od",
        156.0,
        REC,
        f"{_SM7A3} & {_IPC24A} p. 3: Hartzell HC-A2VK-1 steel clamping hub rear mounting flange OD clearing 4.75 in BC (range 150 to 162 mm)",
    ),
    "hub_flange_t": mm_claim(
        "hub_flange_t",
        24.0,
        REC,
        f"{_SM7A3}: Hartzell HC-A2VK-1 rear mounting flange thickness aft of blade clamping barrel (range 20 to 28 mm)",
    ),
    "hub_blade_axis_offset": mm_claim(
        "hub_blade_axis_offset",
        62.0,
        REC,
        f"{_SM7A3}, {_N8266P_EXT} A6 & {_LOOSE_PH} photo 14: axial distance from HC-A2VK-1 aft seat to V8433N-7 blade pitch axis (range 54 to 70 mm)",
    ),
    "hub_body_x_len": mm_claim(
        "hub_body_x_len",
        104.0,
        REC,
        f"{_SM7A3}: Hartzell HC-A2VK-1 split steel hub axial body length aft of hydraulic pitch cylinder (range 95 to 114 mm)",
    ),
    "hub_barrel_od": mm_claim(
        "hub_barrel_od",
        96.0,
        REC,
        f"{_SM7A3}: Hartzell HC-A2VK-1 blade-retention socket barrel OD (range 90 to 104 mm)",
    ),
    "hub_blade_span": mm_claim(
        "hub_blade_span",
        214.0,
        REC,
        f"{_SM7A3}: Hartzell HC-A2VK-1 hub span across both blade retention sockets inside 305 mm spinner (range 200 to 228 mm)",
    ),
    "hub_pitch_cyl_od": mm_claim(
        "hub_pitch_cyl_od",
        116.0,
        REC,
        f"{_SM7A3}: Hartzell HC-A2VK-1 forward hydraulic constant-speed pitch cylinder OD inside spinner (range 108 to 124 mm)",
    ),
    "hub_pitch_cyl_len": mm_claim(
        "hub_pitch_cyl_len",
        130.0,
        REC,
        f"{_SM7A3}: Hartzell HC-A2VK-1 forward hydraulic pitch cylinder length inside spinner (range 115 to 145 mm)",
    ),
    "pilot_bore": in_claim(
        "pilot_bore",
        2.25,
        D,
        "Lycoming O-540 AS-127 / SAE No. 2 crankshaft flange pilot diameter (2.250 in = 57.15 mm)",
    ),
    "bolt_dia": in_claim(
        "bolt_dia",
        0.500,
        D,
        f"{_SM7A3} & Lycoming SI-1098Q: 6x 1/2-20 Hartzell propeller mounting bolts",
    ),
    "bolt_hole_dia": mm_claim(
        "bolt_hole_dia",
        13.2,
        DRV,
        "1/2-20 bolt (12.70 mm) plus 0.50 mm diametral clearance",
    ),
    "bolt_head_af": in_claim(
        "bolt_head_af",
        0.750,
        D,
        "AN8 / Hartzell 1/2-20 hex bolt head across flats (3/4 in)",
    ),
    "bolt_head_h": in_claim(
        "bolt_head_h",
        0.344,
        D,
        "AN8 / Hartzell 1/2-20 hex bolt head height (11/32 in)",
    ),
    "adapter_od": mm_claim(
        "adapter_od",
        300.0,
        REC,
        f"{_IPC24A} p. 3 (16444-00) & {_SM7A3} para 7A-17a-b: spinner bulkhead adapter mating to LW-16064 starter ring support (300 mm OD) inside 16443-00 dome (range 296 to 303 mm)",
    ),
    "adapter_id": mm_claim(
        "adapter_id",
        162.0,
        REC,
        f"{_SM7A3} item 4 (16444-00): central clearance bore around HC-A2VK-1 rear mounting flange (156 mm OD + 6 mm radial clearance)",
    ),
    "adapter_t": mm_claim(
        "adapter_t",
        3.5,
        REC,
        f"{_SM7A3} item 4 (16444-00): aluminum bulkhead plate thickness bolted to LW-16064 with 12x bolts (range 2.5 to 5.0 mm)",
    ),
    "adapter_rim_depth": mm_claim(
        "adapter_rim_depth",
        16.0,
        REC,
        f"{_SM7A3} item 4 (16444-00): forward cylindrical skirt flange carrying spinner attachment screws (range 12 to 22 mm)",
    ),
    "adapter_bolt_circle": mm_claim(
        "adapter_bolt_circle",
        270.0,
        REC,
        f"{_SM7A3} para 7A-17b: 12x bulkhead-to-starter-ring-support bolt circle inside LW-16064 300 mm OD (range 256 to 280 mm)",
    ),
    "spinner_base_dia": mm_claim(
        "spinner_base_dia",
        305.0,
        REC,
        f"{_IPC24A} p. 3 (16443-00) & {_N8266P_EXT} A1 (122 px spinner / 783 px across 77 in Hartzell tips = 304.7 mm; range 300.8 to 306.5 mm across 76 to 77-7/16 in)",
    ),
    "spinner_length": mm_claim(
        "spinner_length",
        360.0,
        REC,
        f"{_IPC24A} p. 3 (16443-00), {_N8266P_EXT} A6 & {_LOOSE_PH} photo 14 (L/D ~ 1.18 on 305 mm base; range 340 to 375 mm)",
    ),
    "spinner_skin_t": mm_claim(
        "spinner_skin_t",
        2.0,
        ILL,
        f"{_IPC24A} p. 3 (16443-00): watertight CAD spun-aluminum dome wall thickness",
    ),
    "spinner_exponent": scalar_claim(
        "spinner_exponent",
        0.62,
        "1",
        REC,
        f"{_LOOSE_PH} photo 14 & {_N8266P_EXT} A6: pointed-ogive power-law exponent r(t) = R*(1-t)^0.62 (range 0.56 to 0.68)",
    ),
    "spinner_cutout_r": mm_claim(
        "spinner_cutout_r",
        54.0,
        REC,
        f"{_LOOSE_PH} photo 14 (16443-00): U-shaped blade-root cutout radius clearing HC-A2VK-1 96 mm clamp socket (range 50 to 58 mm)",
    ),
    "blade_clock_deg": scalar_claim(
        "blade_clock_deg",
        0.0,
        "deg",
        ILL,
        f"{_N8266P_EXT} A1 & {_N8217P} 01: horizontal static display clocking (0 deg / 180 deg) matching A1 reference view",
    ),
    "blade_pitch_offset_deg": scalar_claim(
        "blade_pitch_offset_deg",
        0.0,
        "deg",
        REC,
        "Static ground-pitch reference offset applied to PA24_BLADE_STATIONS twist distribution",
    ),
}

# Reconstructed Hartzell V8433N-7 constant-speed forged-aluminum blade stations:
# (radius_fraction, chord_mm, max_thickness_mm, blade_twist_deg) calibrated to A1_N8266P blade silhouette
# (62 mm shank root exiting spinner, ~155 mm mid-span chord, ~108 mm outer chord near white tip stripe).
PA24_BLADE_STATIONS: tuple[tuple[float, float, float, float], ...] = (
    (0.110, 62.0, 56.0, 44.0),
    (0.175, 82.0, 38.0, 39.0),
    (0.280, 128.0, 26.0, 33.0),
    (0.420, 152.0, 19.5, 28.0),
    (0.580, 156.0, 15.0, 23.5),
    (0.750, 142.0, 11.5, 19.5),
    (0.900, 114.0, 8.2, 16.5),
    (0.975, 84.0, 5.8, 15.0),
    (1.000, 48.0, 4.0, 14.5),
)

PA24_COWLING: dict[str, Claim] = {
    "skin_t": mm_claim(
        "skin_t",
        2.5,
        ILL,
        f"{_IPC25} (SK928-11/-12/-13, 22857-02, 22039-03): watertight CAD aluminum cowling shell thickness (actual sheet ~0.040-0.050 in)",
    ),
    "nose_upper_x_local": mm_claim(
        "nose_upper_x_local",
        1104.0,
        REC,
        f"{_N8266P_EXT} A6 & {_N8217P} 01: forwardmost station of 22039-03 upper nose lip aft of 16443-00 spinner base (~1,130 mm local, ~24 mm axial gap; range 1,090 to 1,115 mm)",
    ),
    "nose_lower_x_local": mm_claim(
        "nose_lower_x_local",
        1124.0,
        REC,
        f"{_N8266P_EXT} A6, {_N8217P} 01, {_COWL_V2} p. 4 & 360-deg V8433N-7 blade-sweep clearance: forwardmost station of raked lower 22039-03 chin jaw below spinner (range 1,115 to 1,135 mm)",
    ),
    "nose_seam_x_local": mm_claim(
        "nose_seam_x_local",
        940.0,
        REC,
        f"{_COWL_V2} pp. 1, 4 (N8107P) & {_N8266P_EXT} A6: riveted parting station between nose bowl 22039-03 and top/side/bottom cowl panels (range 915 to 965 mm)",
    ),
    "nose_split_z": mm_claim(
        "nose_split_z",
        28.0,
        REC,
        f"{_COWL_V2} pp. 1, 4 (N8107P UPPER 02 & BOTTOM 01/02): horizontal height where 22039-03 upper lip (riveted to SK928-11) meets lower/side nose bowl (riveted to 22857-02) (range +5 to +50 mm)",
    ),
    "mouth_center_y": mm_claim(
        "mouth_center_y",
        -15.0,
        DRV,
        f"{_N8266P_EXT} A1 & Part A 3.2 deg right-thrust solve: nose opening centered around spinner axis in airframe-local frame (y_local = -15.1 mm at spinner base)",
    ),
    "mouth_half_w": mm_claim(
        "mouth_half_w",
        290.0,
        REC,
        f"{_N8266P_EXT} A1 (235 px / 783 px * 1,955.8 mm = 587 mm across mouth) & {_COWL_V2} p. 5: half-width of single wide 22039-03 cooling mouth (range 275 to 305 mm)",
    ),
    "mouth_top_z": mm_claim(
        "mouth_top_z",
        168.0,
        REC,
        f"{_N8266P_EXT} A1 & {_COWL_V2} p. 1: inner upper arch height of 22039-03 mouth clearing 305 mm spinner (R = 152.5 mm) by ~15 mm (range 162 to 176 mm)",
    ),
    "mouth_bot_z": mm_claim(
        "mouth_bot_z",
        -178.0,
        REC,
        f"{_N8266P_EXT} A1 & {_COWL_V2} p. 5: inner lower sill height of 22039-03 mouth clearing 305 mm spinner & starter ring gear (range -192 to -168 mm)",
    ),
    "hinge_y_aft": mm_claim(
        "hinge_y_aft",
        332.0,
        REC,
        f"{_COWL_V2} pp. 1-2 (N8107P & Fig. 2-1 plan) & {_N8266P_EXT} A5: lateral |Y| of top piano hinges 189 364 at firewall (range 310 to 355 mm)",
    ),
    "hinge_y_fwd": mm_claim(
        "hinge_y_fwd",
        278.0,
        REC,
        f"{_COWL_V2} pp. 1-2 (N8107P UPPER 02) & {_N8266P_EXT} A5: lateral |Y| of top piano hinges 189 364 at nose-bowl joint (converging forward; range 255 to 300 mm)",
    ),
    "door_rail_z_aft": mm_claim(
        "door_rail_z_aft",
        -335.0,
        REC,
        f"{_COWL_V2} pp. 3, 4, 8 (D-EHHO 24-3211 & N8107P) & {_N8266P_EXT} A4/A5/A6: straight lower door rail height at firewall (range -355 to -315 mm)",
    ),
    "door_rail_z_fwd": mm_claim(
        "door_rail_z_fwd",
        -145.0,
        REC,
        f"{_COWL_V2} pp. 3, 4, 8 (D-EHHO 24-3211 & N8107P) & {_N8266P_EXT} A4/A5/A6: straight lower door rail height at nose-bowl joint (descending aft; range -165 to -125 mm)",
    ),
    "latch_x_1": mm_claim(
        "latch_x_1",
        140.0,
        REC,
        f"{_IPC25} items 14/34 (12707-04 / 12723-00) & {_N8266P_EXT} A4/A5/A6: aft side-cowl latch station along lower rail (range 115 to 165 mm)",
    ),
    "latch_x_2": mm_claim(
        "latch_x_2",
        475.0,
        REC,
        f"{_IPC25} items 14/34 & {_N8266P_EXT} A4/A5/A6: middle side-cowl latch station along lower rail (range 445 to 505 mm)",
    ),
    "latch_x_3": mm_claim(
        "latch_x_3",
        795.0,
        REC,
        f"{_IPC25} items 14/34 & {_N8266P_EXT} A4/A5/A6: forward side-cowl latch station along lower rail (range 765 to 825 mm)",
    ),
    "oil_plate_x_center": mm_claim(
        "oil_plate_x_center",
        465.0,
        REC,
        f"{_IPC25} item 10 (18872-10, 24-1 to 24-3433) & {_COWL_V2} p. 1 (N8107P): port-side top-cowl oil filler access plate center X aligned above O-540 oil filler neck (range 425 to 505 mm)",
    ),
    "oil_plate_y_center": mm_claim(
        "oil_plate_y_center",
        135.0,
        REC,
        f"{_IPC25} item 10 (18872-10) & {_COWL_V2} p. 1 (N8107P UPPER 02): port-side (+Y) oil filler access plate center Y (range 105 to 165 mm)",
    ),
    "oil_plate_len": mm_claim(
        "oil_plate_len",
        140.0,
        REC,
        f"{_IPC25} item 10 (18872-10) & {_COWL_V2} p. 1: oil filler plate axial length (range 120 to 160 mm)",
    ),
    "oil_plate_w": mm_claim(
        "oil_plate_w",
        118.0,
        REC,
        f"{_IPC25} item 10 (18872-10) & {_COWL_V2} p. 1: oil filler plate lateral width (range 100 to 135 mm)",
    ),
    "scoop_x_mouth": mm_claim(
        "scoop_x_mouth",
        1048.0,
        REC,
        f"{_IPC25} item 23 (23134-00) & {_N8266P_EXT} A6 / {_N8217P} 01: carburetor air scoop forward lip X (range 1,025 to 1,075 mm)",
    ),
    "scoop_x_aft": mm_claim(
        "scoop_x_aft",
        815.0,
        REC,
        f"{_IPC25} item 23 (23134-00) & {_COWL_V2} p. 5: carburetor air scoop aft blend station on lower chin (range 785 to 845 mm)",
    ),
    "scoop_mouth_w": mm_claim(
        "scoop_mouth_w",
        190.0,
        REC,
        f"{_N8266P_EXT} A1 (85 px / 783 px * 1,955.8 mm = 212 mm outer fairing, ~190 mm oval mouth) & {_COWL_V2} p. 5 (range 170 to 210 mm)",
    ),
    "scoop_mouth_h": mm_claim(
        "scoop_mouth_h",
        92.0,
        REC,
        f"{_N8266P_EXT} A1 & {_N8217P} 01: carburetor air scoop oval mouth height (range 80 to 105 mm)",
    ),
    "scoop_center_z": mm_claim(
        "scoop_center_z",
        -408.0,
        REC,
        f"{_N8266P_EXT} A1/A6 & {_N8217P} 01: carburetor air scoop oval mouth center Z below thrust line (range -430 to -385 mm)",
    ),
    "cabin_inlet_x": mm_claim(
        "cabin_inlet_x",
        695.0,
        REC,
        f"{_IPC13B} items 1-3 (21933-00 / 21932-00), {_COWL_V2} p. 5, {_N8266P_EXT} A1/A5 & 18_N8333P: paired small oval cabin fresh-air inlet forward lip X (range 665 to 730 mm)",
    ),
    "cabin_inlet_y": mm_claim(
        "cabin_inlet_y",
        248.0,
        REC,
        f"{_IPC13B}, {_N8266P_EXT} A1/A5 & 18_N8333P: paired lower-cheek cabin air inlet lateral |Y| flanking nose gear opening (range 225 to 268 mm)",
    ),
    "cabin_inlet_w": mm_claim(
        "cabin_inlet_w",
        64.0,
        REC,
        f"{_IPC13B} (21933-00) & 18_N8333P: small oval cabin air inlet mouth width (range 54 to 74 mm)",
    ),
    "cabin_inlet_h": mm_claim(
        "cabin_inlet_h",
        38.0,
        REC,
        f"{_IPC13B} (21933-00) & 18_N8333P: small oval cabin air inlet mouth height (range 32 to 46 mm)",
    ),
    "gear_slot_x_aft": mm_claim(
        "gear_slot_x_aft",
        195.0,
        REC,
        f"{_COWL_V2} p. 5 (24_N8107P / 25_N8107P): forward step from wide aft cooling-air exit notch into nose-gear strut slot (range 170 to 220 mm)",
    ),
    "gear_slot_x_fwd": mm_claim(
        "gear_slot_x_fwd",
        625.0,
        REC,
        f"{_COWL_V2} p. 5 (24_N8107P / 25_N8107P) & 18_N8333P: forward edge of nose-gear strut opening aft of carb scoop (range 595 to 655 mm)",
    ),
    "gear_slot_half_w": mm_claim(
        "gear_slot_half_w",
        108.0,
        REC,
        f"{_COWL_V2} p. 5 (24_N8107P / 25_N8107P), {_N8266P_EXT} A6 & 07_N8217P: half-width of rectangular nose-gear strut cutout in 22857-02 belly (range 95 to 122 mm)",
    ),
    "cooling_exit_half_w": mm_claim(
        "cooling_exit_half_w",
        225.0,
        REC,
        f"{_COWL_V2} p. 5 (24_N8107P / 25_N8107P): half-width of aft belly cooling-air exit notch at firewall edge (range 200 to 250 mm)",
    ),
    "gear_door_x_aft": mm_claim(
        "gear_door_x_aft",
        230.0,
        REC,
        f"{_IPC25} item 17 (21112-00), {_N8266P_EXT} A6 & {_N8217P} 01/07: single starboard-hinged nose gear door aft edge X (range 205 to 255 mm)",
    ),
    "gear_door_x_fwd": mm_claim(
        "gear_door_x_fwd",
        545.0,
        REC,
        f"{_IPC25} item 17 (21112-00), {_N8266P_EXT} A6 & {_N8217P} 01/07: single starboard-hinged nose gear door forward edge X (range 515 to 575 mm)",
    ),
    "gear_door_w": mm_claim(
        "gear_door_w",
        196.0,
        REC,
        f"{_IPC25} item 17 (21112-00), {_N8266P_EXT} A6 & 01/07_N8217P: single nose gear door span across belly cutout when closed (range 180 to 215 mm)",
    ),
    "gear_door_t": mm_claim(
        "gear_door_t",
        4.0,
        REC,
        f"{_IPC25} item 17 (21112-00) & 07_N8217P: flanged sheet-metal nose gear door thickness (range 2.5 to 6.0 mm)",
    ),
    "gear_door_open_deg": scalar_claim(
        "gear_door_open_deg",
        96.0,
        "deg",
        REC,
        f"{_N8266P_EXT} A6, {_N8217P} 01/07 & 18_N8333P: extended-gear ground resting angle of 21112-00 hanging slightly outward below starboard slot edge (0 deg = retracted/closed flush)",
    ),
}

# Reconstructed airframe-local OML cross-section loft stations for PA-24-250 cowling:
# (x_local_mm, half_width_mm, top_z_mm, bottom_z_mm, cheek_z_mm, n_upper, n_lower, center_y_mm)
# Exact match to 23066-00 firewall edge at x_local = 0; smooth flat-sided taper clearing all six O-540 cylinders
# (Cyl 6 +448.7 mm at x=550, Cyl 1 -428.7 mm at x=800..940, Cyl 2 +423.3 mm at x=940..980) and MA-4-5 carburetor
# (-465.2 mm at x=600..800), curving into the wide single-mouth Comanche nose bowl 22039-03 and full rounded chin.
PA24_COWL_STATIONS: tuple[tuple[float, float, float, float, float, float, float, float], ...] = (
    (0.0, 545.0, 355.0, -565.0, 63.0, 2.55, 2.38, 0.0),
    (220.0, 524.0, 330.0, -556.0, 54.0, 2.40, 2.25, -1.0),
    (460.0, 496.0, 302.0, -540.0, 44.0, 2.30, 2.15, -2.5),
    (700.0, 472.0, 274.0, -514.0, 34.0, 2.25, 2.10, -5.0),
    (860.0, 456.0, 254.0, -486.0, 26.0, 2.22, 2.08, -8.0),
    (950.0, 448.0, 242.0, -460.0, 18.0, 2.20, 2.05, -10.5),
    (1025.0, 408.0, 226.0, -422.0, 6.0, 2.18, 2.02, -13.0),
    (1078.0, 364.0, 208.0, -366.0, -6.0, 2.15, 2.00, -14.5),
    (1112.0, 326.0, 192.0, -304.0, -16.0, 2.12, 2.00, -15.0),
)

ALL_CLAIMS: dict[str, Claim] = {
    **{f"datum.{k}": v for k, v in PA24_AIRFRAME_DATUMS.items()},
    **{f"firewall.{k}": v for k, v in PA24_FIREWALL.items()},
    **{f"mount.{k}": v for k, v in PA24_ENGINE_MOUNT.items()},
    **{f"shock.{k}": v for k, v in PA24_SHOCK_MOUNTS.items()},
    **{f"propeller.{k}": v for k, v in PA24_PROPELLER.items()},
    **{f"cowling.{k}": v for k, v in PA24_COWLING.items()},
}

# Outer shape of the cowling measured again from photographs, replacing PA24_COWL_STATIONS once the owner has approved it.
PA24_COWL_SHAPE: dict[str, Claim] = {
    "nose_seam_x_local": mm_claim(
        "nose_seam_x_local",
        1020.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: seam between nose bowl and cowl (range 1005 to 1030 mm)",
    ),
    "nose_seam_center_y": mm_claim(
        "nose_seam_center_y",
        -22.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: middle of the seam, to starboard like the spinner it follows (range -30 to -12 mm)",
    ),
    "mouth_center_y": mm_claim(
        "mouth_center_y",
        -12.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: middle of the opening (range -18 to -5 mm)",
    ),
    "lip_crest_x": mm_claim(
        "lip_crest_x",
        1120.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: front of the rolled lip, just aft of the spinner rim (range 1105 to 1130 mm)",
    ),
    "lip_inner_x": mm_claim(
        "lip_inner_x",
        1085.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: inner edge of the opening; the rivet line of the upper lip ends at 1089 mm (range 1070 to 1100 mm)",
    ),
    "lip_end_x": mm_claim(
        "lip_end_x",
        1040.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: the lip runs about 45 mm straight back inside, photos 10 and 13 (range 1025 to 1060 mm)",
    ),
    "scoop_center_y": mm_claim(
        "scoop_center_y",
        20.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: middle of the scoop mouth (range 5 to 30 mm)",
    ),
    "scoop_center_z": mm_claim(
        "scoop_center_z",
        -436.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: middle of the scoop mouth (range -445 to -425 mm)",
    ),
    "spinner_base_dia": mm_claim(
        "spinner_base_dia",
        352.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: spinner outline in photos 13 to 17, scaled by the propeller, track and wheelbase (range 345 to 369 mm)",
    ),
    "spinner_length": mm_claim(
        "spinner_length",
        353.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: spinner outline in photos 13 to 17 (range 345 to 365 mm)",
    ),
    "chin_sweep": Claim(
        "chin_sweep",
        0.72,
        "ratio",
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: how early the chin sweeps up ahead of the seam; 1 is a plain quarter ellipse (range 0.6 to 0.85)",
    ),
}

PA24_COWL_CURVES: dict[str, tuple[tuple[float, ...], ...]] = {
    # Half sections (y, z) from the top centre to the bottom centre, airframe-local mm; mirrored for starboard.
    "firewall": ((0, 244), (150, 239), (289, 226), (373, 212), (440, 192), (505, 146), (548, 92), (574, 20), (584, -60), (582, -150),
                 (572, -260), (553, -350), (524, -439), (484, -505), (420, -560), (330, -600), (200, -624), (0, -632)),
    "middle": ((0, 228), (140, 221), (270, 200), (380, 165), (445, 120), (490, 55), (515, -25), (522, -110), (515, -210), (500, -300),
               (478, -375), (440, -450), (380, -515), (300, -560), (180, -589), (0, -599)),
    "seam": ((0, 207), (150, 196), (297, 153), (361, 119), (413, 76), (448, 34), (464, -20), (467, -75), (461, -125), (446, -175),
             (413, -230), (367, -276), (290, -330), (190, -370), (0, -395)),
    # Inner edge of the cooling opening, about its own centre: an arch over the spinner between two low eyes.
    "opening": ((0, 181), (60, 170.8), (110, 143.7), (140, 114), (158, 88), (174, 68), (198, 55), (240, 50), (285, 46), (325, 34),
                (353, 12), (373, -19), (381, -52), (378, -82), (366, -117), (340, -148), (303, -173), (258, -191), (199, -204), (130, -212), (0, -218)),
    # Front crest of the rolled lip, about the opening's centre: thin over the spinner, about 42 mm outside the opening elsewhere.
    "crest": ((0, 192), (70, 184), (130, 162), (185, 132), (240, 109), (295, 92), (345, 69), (385, 36), (411, -4), (424, -50),
              (421, -92), (406, -136), (376, -177), (332, -208), (277, -231), (210, -246), (120, -255), (0, -259)),
    # Scoop fairing 23134-00: x, half width, top z, bottom z, corner power, lean (mm of x per mm of z), from inside the mouth to the belly.
    "scoop": ((985, 112, -388, -484, 2.2, 0.1), (1038, 114, -386, -486, 2.2, 0.32), (1048, 117, -382, -490, 2.25, 0.32),
              (1050, 123, -375, -496, 2.35, 0.32), (1046, 138, -355, -510, 2.6, 0.32), (1040, 158, -330, -521, 2.9, 0.3),
              (1022, 178, -306, -533, 3.2, 0.24), (985, 192, -292, -547, 3.4, 0.12), (900, 202, -300, -566, 3.6, 0.0),
              (800, 210, -330, -583, 3.6, 0.0), (690, 214, -400, -593, 3.4, 0.0), (590, 216, -480, -598, 3.2, 0.0)),
}
