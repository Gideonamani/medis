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

_OPENINGS = "photo measurement: scripts/solve_pa24_firewall_openings.py"

PA24_FIREWALL: dict[str, Claim] = {
    "half_width_max": mm_claim(
        "half_width_max",
        526.0,
        REC,
        "photo measurement: widest point, at z=-60 mm, from N8266P photos A2 and A3 (doors open), where the skin passes close outside the mount foot; photo 15 shows the wider cabin behind it (range 490 to 555 mm)",
    ),
    "top_z": mm_claim(
        "top_z",
        244.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: top edge (range 235 to 252 mm)",
    ),
    "bottom_z": mm_claim(
        "bottom_z",
        -632.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: belly line (range -645 to -575 mm)",
    ),
    "cheek_z": mm_claim(
        "cheek_z",
        63.0,
        REC,
        f"{_LOOSE_PH} photos 7-9, {_N8266P} A2/A3 & scripts/solve_pa24_mount_cameras.py: maximum cheek width shoulder aligned with lowered horizontal crossbeam 22259-07 (solved +49.2 to +64.7 mm)",
    ),
    "lower_corner_y": mm_claim(
        "lower_corner_y",
        491.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: half width at the lower mount fittings (range 475 to 505 mm)",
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
    "crossbeam_lip_h": mm_claim(
        "crossbeam_lip_h",
        13.0,
        REC,
        f"{_OPENINGS} photo 7: riveted lip along the top of crossbeam 22259-07",
    ),
    "corner_gusset_inner_y": mm_claim(
        "corner_gusset_inner_y",
        395.0,
        REC,
        f"{_LOOSE_PH} photo 7 & {_IPC5G} item 41: inner end of the triangular corner gusset 20588-05/-06, under the crossbeam",
    ),
    "corner_gusset_low_z": mm_claim(
        "corner_gusset_low_z",
        -56.0,
        REC,
        f"{_LOOSE_PH} photo 7 & {_IPC5G} item 41: lower end of the triangular corner gusset",
    ),
    "well_angle_top_y": mm_claim(
        "well_angle_top_y",
        72.0,
        REC,
        f"{_OPENINGS}: outer edge of the upright angles 22259-05/-08 from the crossbeam down to the wheel well (68 to 77 mm in photo 27)",
    ),
    "well_angle_mid_y": mm_claim(
        "well_angle_mid_y",
        96.0,
        REC,
        f"{_OPENINGS}: outer edge of the upright angles level with the steering boots",
    ),
    "well_angle_mid_z": mm_claim(
        "well_angle_mid_z",
        -280.0,
        REC,
        f"{_OPENINGS}: height at which well_angle_mid_y was read",
    ),
    "well_angle_low_y": mm_claim(
        "well_angle_low_y",
        135.0,
        REC,
        f"{_OPENINGS}: outer edge of the upright angles at their lower end (photo 7)",
    ),
    "well_angle_low_z": mm_claim(
        "well_angle_low_z",
        -455.0,
        REC,
        f"{_OPENINGS}: lower end of the upright angles (photo 7)",
    ),
    "well_angle_flat_w": mm_claim(
        "well_angle_flat_w",
        18.0,
        REC,
        f"{_LOOSE_PH} photo 7: width of the riveted flat of the upright angles",
    ),
    "wheel_well_bottom_half_w": mm_claim(
        "wheel_well_bottom_half_w",
        135.0,
        REC,
        f"{_OPENINGS}: inner lower corner of each firewall half (131 to 139 mm in photo 27)",
    ),
    "wheel_well_corner_r": mm_claim(
        "wheel_well_corner_r",
        38.0,
        REC,
        "photo 27 (N8351P): rounded upper corners of the wheel-well cover 20567-07",
    ),
    "wheel_well_top_z": mm_claim(
        "wheel_well_top_z",
        -166.0,
        REC,
        f"{_OPENINGS}: top of the nose-wheel opening, at the shelf 20567-03 between the upright angles (-172 to -156 mm in photo 27)",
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
    "hot_box_inner_y": mm_claim(
        "hot_box_inner_y",
        396.0,
        REC,
        f"{_OPENINGS}: hot-air box 22343-00, inner edge of its plate |Y|; photo 27, both sides",
    ),
    "hot_box_outer_y": mm_claim(
        "hot_box_outer_y",
        494.0,
        REC,
        f"{_OPENINGS}: hot-air box 22343-00, outer edge of its plate |Y|, just inside the firewall rim; hidden behind the box in photo 27",
    ),
    "hot_box_front_inner_y": mm_claim(
        "hot_box_front_inner_y",
        415.0,
        REC,
        f"{_OPENINGS}: hot-air box 22343-00, inner edge of its front face |Y|: the inner side slopes; photo 27, both sides",
    ),
    "hot_box_front_outer_y": mm_claim(
        "hot_box_front_outer_y",
        486.0,
        REC,
        f"{_OPENINGS}: hot-air box 22343-00, outer edge of its front face |Y|; photo 27, both sides",
    ),
    "hot_box_top_z": mm_claim(
        "hot_box_top_z",
        -68.0,
        REC,
        f"{_OPENINGS}: hot-air box 22343-00, top; photo 27, both sides",
    ),
    "hot_box_bottom_z": mm_claim(
        "hot_box_bottom_z",
        -138.0,
        REC,
        f"{_OPENINGS}: hot-air box 22343-00, bottom; photo 27, both sides",
    ),
    "hot_box_spigot_y": mm_claim(
        "hot_box_spigot_y",
        460.0,
        REC,
        f"{_OPENINGS}: hot-air box 22343-00, hose spigot |Y|, off centre towards the outside; photo 27, both sides",
    ),
    "hot_box_spigot_z": mm_claim(
        "hot_box_spigot_z",
        -98.0,
        REC,
        f"{_OPENINGS}: hot-air box 22343-00, height of its hose spigot; photo 27, both sides",
    ),
    "hot_box_depth": mm_claim(
        "hot_box_depth",
        60.0,
        REC,
        f"{_OPENINGS}: hot-air box 22343-00 off the firewall, from the length of its side in N8266P photos A2 (about 50 mm) and A3 (about 80 mm)",
    ),
    "cabin_box_rh_inner_y": mm_claim(
        "cabin_box_rh_inner_y",
        346.0,
        REC,
        f"{_OPENINGS}: right fresh-air box 22492-00, inner edge of its plate |Y|; photo 27",
    ),
    "cabin_box_lh_inner_y": mm_claim(
        "cabin_box_lh_inner_y",
        358.0,
        REC,
        f"{_OPENINGS}: left fresh-air box 22492-00, inner edge of its plate |Y|, further out than the right one; photo 27",
    ),
    "cabin_box_outer_y": mm_claim(
        "cabin_box_outer_y",
        480.0,
        REC,
        f"{_OPENINGS}: fresh-air box 22492-00, outer edge of its plate |Y|, just inside the firewall rim; hidden behind the box in photo 27",
    ),
    "cabin_box_front_inner_y": mm_claim(
        "cabin_box_front_inner_y",
        409.0,
        REC,
        f"{_OPENINGS}: fresh-air box 22492-00, inner edge of its front face |Y|: the inner side slopes; photo 27, right side",
    ),
    "cabin_box_front_outer_y": mm_claim(
        "cabin_box_front_outer_y",
        473.0,
        REC,
        f"{_OPENINGS}: fresh-air box 22492-00, outer edge of its front face |Y|; photo 27, both sides",
    ),
    "cabin_box_top_z": mm_claim(
        "cabin_box_top_z",
        -321.0,
        REC,
        f"{_OPENINGS}: fresh-air box 22492-00, top; photo 27, both sides",
    ),
    "cabin_box_bottom_z": mm_claim(
        "cabin_box_bottom_z",
        -405.0,
        REC,
        f"{_OPENINGS}: fresh-air box 22492-00, bottom; photo 27, both sides",
    ),
    "cabin_box_spigot_y": mm_claim(
        "cabin_box_spigot_y",
        447.0,
        REC,
        f"{_OPENINGS}: fresh-air box 22492-00, hose spigot |Y|, off centre towards the outside; photo 27, both sides",
    ),
    "cabin_box_spigot_z": mm_claim(
        "cabin_box_spigot_z",
        -370.0,
        REC,
        f"{_OPENINGS}: fresh-air box 22492-00, height of its hose spigot; photo 27, both sides",
    ),
    "cabin_box_depth": mm_claim(
        "cabin_box_depth",
        86.0,
        REC,
        f"{_OPENINGS}: fresh-air box 22492-00 off the firewall, from the length of its side in N8266P photos A2 and A3",
    ),
    "air_box_corner_r": mm_claim(
        "air_box_corner_r",
        6.0,
        ILL,
        f"{_LOOSE_PH} photo 8: folded sheet corners of the air boxes",
    ),
    "air_box_wall_t": mm_claim(
        "air_box_wall_t",
        1.5,
        ILL,
        f"{_GROUND} Fig. 13B items 4 and 10: sheet metal box wall, thicker than the real sheet",
    ),
    "air_box_spigot_len": mm_claim(
        "air_box_spigot_len",
        28.0,
        REC,
        f"{_LOOSE_PH} photo 8: length of the hose spigot, a little over half its diameter",
    ),
    "steering_rh_y": mm_claim(
        "steering_rh_y",
        -143.0,
        REC,
        f"{_OPENINGS}: right steering-rod boot (-147 to -138 mm in photos 7 and 27)",
    ),
    "steering_lh_y": mm_claim(
        "steering_lh_y",
        139.0,
        REC,
        f"{_OPENINGS}: left steering-rod boot (132 to 140 mm in photos 9 and 27)",
    ),
    "steering_z": mm_claim(
        "steering_z",
        -277.0,
        REC,
        f"{_OPENINGS}: steering-rod boots, height; {_INST_PH} photo 8 shows the rods passing through rubber boots here",
    ),
    "steering_flange_od": mm_claim(
        "steering_flange_od",
        82.0,
        REC,
        f"{_OPENINGS}: round four-screw boot flange; 84 to 90 mm in photos 7 and 9, drawn a little smaller so that it clears the upright angle",
    ),
    "steering_opening_dia": mm_claim(
        "steering_opening_dia",
        40.0,
        REC,
        f"{_OPENINGS}: steering-rod hole; 33 mm in photo 7 and 45 mm in photo 9",
    ),
    "control_shaft_y": mm_claim(
        "control_shaft_y",
        270.0,
        REC,
        f"{_OPENINGS}: control-wheel shaft hole in the crossbeam |Y| (264 to 276 mm on both sides of photo 27)",
    ),
    "control_shaft_z": mm_claim(
        "control_shaft_z",
        59.0,
        REC,
        f"{_OPENINGS}: control-wheel shaft hole in the crossbeam, height",
    ),
    "control_shaft_dia": mm_claim(
        "control_shaft_dia",
        24.0,
        REC,
        f"{_OPENINGS}: control-wheel shaft hole; 22 mm wide in photo 7, a shaft stands in it in photo 9",
    ),
    "control_hole_1_y": mm_claim(
        "control_hole_1_y",
        -31.5,
        REC,
        f"{_OPENINGS}: engine control hole 1 of 3 in the middle bay of photo 27, each between two screw holes. Provisional: N8351P is modified; Fig. 29 lists four seal plates 22103-02 from 24-2202 up",
    ),
    "control_hole_1_z": mm_claim(
        "control_hole_1_z",
        -51.0,
        REC,
        f"{_OPENINGS}: engine control hole 1 of 3 in the middle bay, height",
    ),
    "control_hole_2_y": mm_claim(
        "control_hole_2_y",
        14.0,
        REC,
        f"{_OPENINGS}: engine control hole 2 of 3 in the middle bay of photo 27, each between two screw holes. Provisional: N8351P is modified; Fig. 29 lists four seal plates 22103-02 from 24-2202 up",
    ),
    "control_hole_2_z": mm_claim(
        "control_hole_2_z",
        -25.0,
        REC,
        f"{_OPENINGS}: engine control hole 2 of 3 in the middle bay, height",
    ),
    "control_hole_3_y": mm_claim(
        "control_hole_3_y",
        41.6,
        REC,
        f"{_OPENINGS}: engine control hole 3 of 3 in the middle bay of photo 27, each between two screw holes. Provisional: N8351P is modified; Fig. 29 lists four seal plates 22103-02 from 24-2202 up",
    ),
    "control_hole_3_z": mm_claim(
        "control_hole_3_z",
        -50.5,
        REC,
        f"{_OPENINGS}: engine control hole 3 of 3 in the middle bay, height",
    ),
    "control_hole_4_y": mm_claim(
        "control_hole_4_y",
        27.0,
        REC,
        f"{_OPENINGS}: hole in the crown of the 1959 firewall, straight behind the tachometer drive. Fig. 29 draws the tachometer cable through a seal plate of its own, the fourth 22103-02. Provisional: not seen on a firewall from 24-2299 up",
    ),
    "control_hole_4_z": mm_claim("control_hole_4_z", 164.0, REC, "as control_hole_4_y"),
    "control_hole_dia": mm_claim(
        "control_hole_dia",
        20.0,
        REC,
        f"{_OPENINGS}: engine control holes, about 20 mm wide in photo 27",
    ),
    "control_screw_pitch": mm_claim(
        "control_screw_pitch",
        38.0,
        REC,
        f"{_OPENINGS}: screw holes beside each engine control hole, 19 to 22 mm either way in photo 27",
    ),
    "control_plate_w": mm_claim(
        "control_plate_w",
        24.0,
        ILL,
        f"{_OPENINGS}: seal plate 22103-02: covers the hole and both screws; its outline is not seen on a later firewall",
    ),
    "control_cable_dia": mm_claim(
        "control_cable_dia",
        8.0,
        ILL,
        f"{_OPENINGS}: one control cable in its sheath through each seal plate",
    ),
    "cable_hole_1_y": mm_claim(
        "cable_hole_1_y",
        400.0,
        REC,
        f"{_OPENINGS}: upper left cable hole, just below the crossbeam in photo 27; two cables leave it in A3",
    ),
    "cable_hole_1_z": mm_claim(
        "cable_hole_1_z",
        0.0,
        REC,
        f"{_OPENINGS}: upper left cable hole, height",
    ),
    "cable_hole_2_y": mm_claim(
        "cable_hole_2_y",
        428.0,
        REC,
        f"{_OPENINGS}: lower left cable hole, outboard of the first in photo 27; a round fitting stands there in A3",
    ),
    "cable_hole_2_z": mm_claim(
        "cable_hole_2_z",
        -33.0,
        REC,
        f"{_OPENINGS}: lower left cable hole, height",
    ),
    "cable_hole_dia": mm_claim(
        "cable_hole_dia",
        21.0,
        REC,
        f"{_OPENINGS}: left cable holes, 20 to 23 mm wide in photo 27",
    ),
    "cable_grommet_bore": mm_claim(
        "cable_grommet_bore",
        12.0,
        ILL,
        f"{_OPENINGS}: left cable grommets: room for two cables as in A3",
    ),
    "defrost_plate_y": mm_claim(
        "defrost_plate_y",
        120.0,
        REC,
        f"{_OPENINGS}: defroster plate 22352-00 (Fig. 13B item 26). Provisional: {_N8266P} A3 shows the hose going to the crown left of the middle; the plate itself is hidden",
    ),
    "defrost_plate_z": mm_claim(
        "defrost_plate_z",
        140.0,
        REC,
        f"{_OPENINGS}: height of the defroster plate, provisional like its Y",
    ),
    "defrost_plate_w": mm_claim(
        "defrost_plate_w",
        76.0,
        ILL,
        f"{_OPENINGS}: square plate 22352-00 in the proportions of Fig. 13B, about twice its tube",
    ),
    "defrost_tube_od": mm_claim(
        "defrost_tube_od",
        38.0,
        ILL,
        f"{_OPENINGS}: tube of the defroster plate; the hose in {_N8266P} A3 is about 1-1/2 in across",
    ),
    "crown_fitting_1_y": mm_claim("crown_fitting_1_y", -422.0, REC, f"{_OPENINGS}: {_N8266P} photo A2 through its solved camera, good to about 15 mm, taken on the inboard side, which leaves the closed door 10 mm; G-ODAL (24-3364) shows the same: the upper one of three hose fittings at the upper right"),
    "crown_fitting_1_z": mm_claim("crown_fitting_1_z", 130.0, REC, f"{_OPENINGS}: {_N8266P} photo A2 through its solved camera, good to about 15 mm, taken on the inboard side, which leaves the closed door 10 mm; G-ODAL (24-3364) shows the same: the upper one of three hose fittings at the upper right"),
    "crown_fitting_2_y": mm_claim("crown_fitting_2_y", -448.0, REC, f"{_OPENINGS}: {_N8266P} photo A2 through its solved camera, good to about 15 mm, taken on the inboard side, which leaves the closed door 10 mm; G-ODAL (24-3364) shows the same: the lower outboard one"),
    "crown_fitting_2_z": mm_claim("crown_fitting_2_z", 103.5, REC, f"{_OPENINGS}: {_N8266P} photo A2 through its solved camera, good to about 15 mm, taken on the inboard side, which leaves the closed door 10 mm; G-ODAL (24-3364) shows the same: the lower outboard one"),
    "crown_fitting_3_y": mm_claim("crown_fitting_3_y", -418.0, REC, f"{_OPENINGS}: {_N8266P} photo A2 through its solved camera, good to about 15 mm, taken on the inboard side, which leaves the closed door 10 mm; G-ODAL (24-3364) shows the same: the lower inboard one"),
    "crown_fitting_3_z": mm_claim("crown_fitting_3_z", 104.0, REC, f"{_OPENINGS}: {_N8266P} photo A2 through its solved camera, good to about 15 mm, taken on the inboard side, which leaves the closed door 10 mm; G-ODAL (24-3364) shows the same: the lower inboard one"),
    "crown_line_y": mm_claim("crown_line_y", -388.0, REC, f"{_OPENINGS}: {_N8266P} photo A2 through its solved camera, good to about 15 mm, taken on the inboard side, which leaves the closed door 10 mm; G-ODAL (24-3364) shows the same line coming out of a round hole with no hose fitting, between the upper hose and the inner lower one"),
    "crown_line_z": mm_claim("crown_line_z", 108.0, REC, f"{_OPENINGS}: {_N8266P} photo A2 through its solved camera, good to about 15 mm, taken on the inboard side, which leaves the closed door 10 mm; G-ODAL (24-3364) shows the same line, height"),
    "crown_line_hole": mm_claim("crown_line_hole", 14.0, ILL, f"{_OPENINGS}: G-ODAL: round black hole or grommet, rather smaller than the hose nuts beside it"),
    "air_box_spigot_od": in_claim(
        "air_box_spigot_od",
        2.0,
        D,
        f"{_GROUND} Fig. 13B items 3, 9 and 9a: cabin air and hot air hoses 10525 have a 2 in inside diameter, so the spigots are 2 in outside",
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
        443.0,
        REC,
        "scripts/solve_pa24_nose_gear_points.py: where the sight lines of AWI_21497-38.jpg and N8351P photo 27 cross; nose gear trunnion 17164-04, forward of FS 49",
    ),
    "trunnion_y": mm_claim(
        "trunnion_y",
        168.0,
        REC,
        "scripts/solve_pa24_nose_gear_points.py: where the sight lines of AWI_21497-38.jpg and N8351P photo 27 cross; nose gear trunnion 17164-04, half-width between the two",
    ),
    "trunnion_z": mm_claim(
        "trunnion_z",
        -450.0,
        REC,
        "scripts/solve_pa24_nose_gear_points.py: where the sight lines of AWI_21497-38.jpg and N8351P photo 27 cross; nose gear trunnion 17164-04, about 190 mm below the lower engine bosses",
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
        6.0,
        REC,
        "scripts/solve_pa24_nose_gear_points.py: where the sight lines of AWI_21497-38.jpg and N8351P photo 27 cross; drag-link lugs 20803-00: -25 to +7 mm, set to stand clear of the firewall sheet",
    ),
    "drag_lug_y": mm_claim(
        "drag_lug_y",
        147.0,
        REC,
        "scripts/solve_pa24_nose_gear_points.py: where the sight lines of AWI_21497-38.jpg and N8351P photo 27 cross; drag-link lugs 20803-00, half-width, just outside the nose wheel well",
    ),
    "drag_lug_z": mm_claim(
        "drag_lug_z",
        -490.0,
        REC,
        "scripts/solve_pa24_nose_gear_points.py: where the sight lines of AWI_21497-38.jpg and N8351P photo 27 cross; drag-link lugs 20803-00",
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
    "drag_lug_t": mm_claim(
        "drag_lug_t",
        20.0,
        ILL,
        "drag-link lug, thickness of the eye; neither photograph shows its form clearly",
    ),
    "retract_y": mm_claim(
        "retract_y",
        -15.0,
        REC,
        "scripts/solve_pa24_nose_gear_points.py: where the sight lines of AWI_21497-38.jpg and N8351P photo 27 cross; the retraction bracket, near the aircraft centreline and so off the middle of the cross-tube",
    ),
    "retract_tip_x_local": mm_claim(
        "retract_tip_x_local",
        375.0,
        REC,
        "scripts/solve_pa24_nose_gear_points.py: where the sight lines of AWI_21497-38.jpg and N8351P photo 27 cross; lower end of the retraction bracket under the cross-tube",
    ),
    "retract_tip_z": mm_claim(
        "retract_tip_z",
        -336.0,
        REC,
        "scripts/solve_pa24_nose_gear_points.py: where the sight lines of AWI_21497-38.jpg and N8351P photo 27 cross; lower end of the retraction bracket",
    ),
    "retract_tube_od": mm_claim(
        "retract_tube_od",
        16.0,
        REC,
        "N8351P photo 27: upright tube of the retraction bracket, about 14 to 16 mm",
    ),
    "retract_gusset_w": mm_claim(
        "retract_gusset_w",
        52.0,
        REC,
        "N8351P photo 27: width of the collar and of the triangular plate at the cross-tube",
    ),
    "hanger_tab_reach": mm_claim("hanger_tab_reach", 18.0, REC, "AWI_21497-38.jpg: small flat tabs along the right lower outer leg, a little shorter than the tube is thick"),
    "hanger_tab_t": mm_claim("hanger_tab_t", 2.0, ILL, "AWI_21497-38.jpg; welded sheet tab"),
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

_H168 = (
    "Hartzell Manual 168 Rev 3 Fig. 3-1, (B)HC-A2(MV,V)(F,K,L)-1, measured at the scale its 4.75 in K bolt circle gives (its 4.00 in F circle then "
    "reads 101.6 mm; good to about 2 mm)"
)
PA24_PROPELLER: dict[str, Claim] = {
    "blade_shank_dia": mm_claim("blade_shank_dia", 88.8, REC, f"{_H168}; photos 13 and 14 read 89 to 90 in the mouth of the clamp"),
    "blade_butt_dia": mm_claim("blade_butt_dia", 100.6, REC, f"{_H168}: butt held in the clamp"),
    "blade_butt_r": mm_claim("blade_butt_r", 108.0, REC, f"{_H168}: inner end of the blade, out from the crankshaft axis"),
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
    "hub_flange_od": mm_claim("hub_flange_od", 141.4, REC, f"{_H168}: rear mounting flange, round six bolts on 4.75 in"),
    "hub_flange_t": mm_claim("hub_flange_t", 10.3, REC, f"{_H168}: rear mounting flange. Drawn thicker by hub_seat_extra"),
    "hub_blade_axis_offset": mm_claim(
        "hub_blade_axis_offset",
        87.0,
        REC,
        "blade axis from the hub's seat. Photos 13 and 14 (N8052P) put it 86 to 95 mm ahead of the spinner's rim, read on the blade's "
        f"round shank and on the cut-out; {_H168} gives 79.5 from the seat (range 79 to 95 mm)",
    ),
    "hub_seat_extra": mm_claim(
        "hub_seat_extra",
        7.5,
        REC,
        "hub_blade_axis_offset less the 79.5 mm of Hartzell's figure. It goes if the spinner's rim proves to stand farther aft on the engine (F37)",
    ),
    "hub_neck_od": mm_claim("hub_neck_od", 76.0, REC, f"{_H168}: body between the blades"),
    "hub_front": mm_claim("hub_front", 55.2, REC, f"{_H168}: front end of the hub body, ahead of the blade axis"),
    "hub_arm_od": mm_claim("hub_arm_od", 70.6, REC, f"{_H168}: arm that carries each blade"),
    "hub_race_od": mm_claim("hub_race_od", 95.4, REC, f"{_H168}: shoulder over the blade bearing, inside the clamp"),
    "hub_race_r0": mm_claim("hub_race_r0", 66.0, REC, f"{_H168}: inner end of that shoulder, out from the crankshaft axis"),
    "hub_race_r1": mm_claim("hub_race_r1", 103.0, REC, f"{_H168}: outer end of that shoulder"),
    "jack_od": mm_claim("jack_od", 94.0, REC, f"{_H168}: fixed cylinder on the hub's nose"),
    "jack_bore": mm_claim("jack_bore", 80.0, REC, f"{_H168}: as jack_od"),
    "jack_front": mm_claim("jack_front", 132.4, REC, f"{_H168}: front end of that cylinder, ahead of the blade axis"),
    "piston_od": mm_claim("piston_od", 107.4, REC, f"{_H168}: pitch piston that slides over the cylinder"),
    "piston_nose_od": mm_claim("piston_nose_od", 103.3, REC, f"{_H168}: the piston's front half"),
    "piston_aft": mm_claim("piston_aft", 80.8, REC, f"{_H168}, lower half: aft end of the piston at low pitch, ahead of the blade axis"),
    "piston_step": mm_claim("piston_step", 127.7, REC, f"{_H168}, lower half: as piston_aft"),
    "piston_front": mm_claim("piston_front", 167.8, REC, f"{_H168}, lower half: as piston_aft"),
    "rod_dia": mm_claim("rod_dia", 12.8, REC, f"{_H168}: guide rod from the piston to each blade's fork"),
    "rod_aft": mm_claim(
        "rod_aft",
        -44.0,
        ILL,
        f"aft end of that rod, ahead of the blade axis at low pitch. {_H168} hides it inside the guide collar, with a mounting nut straight behind it; "
        "drawn to stay just clear of the propeller bolts at the coarse stop (F38)",
    ),
    "rod_out": mm_claim("rod_out", 23.8, REC, f"{_H168}: that rod's place along the blade"),
    "rod_side": mm_claim("rod_side", 49.0, REC, f"{_H168}: that rod's place across the blade, where it passes the cylinder (range 46 to 50 mm)"),
    "clamp_od": mm_claim("clamp_od", 110.0, REC, f"{_H168}: 108 to 111 mm; photos 13 and 14 read 105 and 110, the owner's marked photo about 120 (another aircraft)"),
    "clamp_bore": mm_claim("clamp_bore", 101.2, REC, f"{_H168}: round the butt of the blade"),
    "clamp_r0": mm_claim("clamp_r0", 47.7, REC, f"{_H168}: inner end of the clamp, out from the crankshaft axis"),
    "clamp_r1": mm_claim("clamp_r1", 149.0, REC, f"{_H168}: outer end of the clamp"),
    "clamp_split_deg": scalar_claim(
        "clamp_split_deg",
        50.0,
        "deg",
        REC,
        f"photos 13 and 14 (N8052P): the split runs 46 to 55 deg round the blade from straight ahead; {_H168} is drawn at 50",
    ),
    "clamp_gap": mm_claim("clamp_gap", 0.8, ILL, "photos 13 and 14: a thin line between the halves"),
    "lug_r": mm_claim("lug_r", 139.7, REC, f"{_H168}: outer clamp bolts, out from the crankshaft axis"),
    "lug_side": mm_claim("lug_side", 58.0, REC, f"{_H168}: outer clamp bolts, out from the blade axis; photos 13 and 14 read 56 to 60"),
    "lug_dia": mm_claim("lug_dia", 18.6, REC, f"{_H168}: round lug for each outer clamp bolt"),
    "lug_len": mm_claim("lug_len", 40.0, REC, "photos 13 and 14, and the owner's marked photo: both halves of a lug together (range 35 to 44 mm)"),
    "clamp_bolt_dia": in_claim("clamp_bolt_dia", 0.375, REC, f"{_H168}: 9.3 mm holes at the outer end"),
    "clamp_inner_bolt_dia": in_claim("clamp_inner_bolt_dia", 0.3125, REC, f"{_H168}: 8.7 mm holes at the inner end"),
    "clamp_inner_r": mm_claim("clamp_inner_r", 57.8, REC, f"{_H168}: inner clamp bolts, out from the crankshaft axis"),
    "clamp_inner_side": mm_claim("clamp_inner_side", 46.5, REC, f"{_H168}: inner clamp bolts, out from the blade axis"),
    "weight_front": mm_claim("weight_front", 118.8, REC, f"{_H168}: front end of the counterweight, ahead of the blade axis"),
    "weight_slug_aft": mm_claim("weight_slug_aft", 93.4, REC, f"{_H168}: joint between the clamp's arm and the bolted-on weight"),
    "weight_r1": mm_claim("weight_r1", 77.7, REC, f"{_H168}: outer side of the counterweight"),
    "weight_side": mm_claim("weight_side", 38.0, REC, f"{_H168}: inner side of its arm, beside the piston; it leaves the round clamp at that height"),
    "weight_thick": mm_claim("weight_thick", 22.0, ILL, "counterweight across the blade; no picture shows it"),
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
    "adapter_t": mm_claim("adapter_t", 2.0, REC, f"{_H168}: sheet of the ring behind the spinner"),
    "adapter_id": mm_claim("adapter_id", 236.0, REC, f"{_H168}: inner edge of its flat, on the starter ring's support"),
    "adapter_cone_r": mm_claim("adapter_cone_r", 146.5, REC, f"{_H168}: where the flat turns into the cone"),
    "adapter_bend_r": mm_claim(
        "adapter_bend_r",
        151.0,
        ILL,
        "the cone is straight in Hartzell's figure and in the owner's marked photo. Ours bends in here to pass the nose of the stand-in starter "
        "ERZ-8011, which reaches 153.5 mm in towards the crankshaft and 43.3 ahead (the Delco-Remy starter is not drawn yet)",
    ),
    "adapter_bend_back": mm_claim("adapter_bend_back", 14.5, ILL, "as adapter_bend_r: how far that bend lies behind the spinner's rim"),
    "adapter_strip": mm_claim("adapter_strip", 28.0, REC, f"{_H168}: straight strip under the spinner's edge; it shows across the open back of each cut-out in the owner's marked photo and in 13"),
    "adapter_bolt_circle": mm_claim(
        "adapter_bolt_circle",
        269.8,
        REC,
        f"{_SM7A3} para 7A-17b: 12 bolts through the starter ring's support LW-16064; {_H168} gives the circle (range 256 to 280 mm)",
    ),
    "spinner_base_dia": mm_claim(
        "spinner_base_dia",
        352.0,
        REC,
        "spinner outline in photos 13 to 17, scaled by the propeller, track and wheelbase (range 345 to 369 mm)",
    ),
    "spinner_length": mm_claim(
        "spinner_length",
        353.0,
        REC,
        "spinner outline in photos 13 to 17 (range 345 to 365 mm)",
    ),
    "spinner_skin_t": mm_claim(
        "spinner_skin_t",
        2.0,
        ILL,
        f"{_IPC24A} p. 3 (16443-00): watertight CAD spun-aluminum dome wall thickness",
    ),
    "spinner_fullness": Claim(
        "spinner_fullness",
        2.3,
        "ratio",
        REC,
        "spinner outline in photos 13 to 17: radius = base radius * (1 - t^fullness)^bluntness, t from rim to tip (range 2.0 to 2.4)",
    ),
    "spinner_bluntness": Claim(
        "spinner_bluntness",
        0.88,
        "ratio",
        REC,
        "spinner outline in photos 13 to 17: radius = base radius * (1 - t^fullness)^bluntness, t from rim to tip (range 0.75 to 0.9)",
    ),
    "spinner_cutout_r": mm_claim("spinner_cutout_r", 84.5, REC, "photos 13 and 14 (N8052P): 85.2 and 84.4 mm fitted on the spinner's surface, round the blade axis"),
    "spinner_tab": mm_claim("spinner_tab", 26.0, REC, "photos 13 and 14: the cut-out narrows this far ahead of the rim, which leaves a screwed tab on each side"),
    "spinner_neck_half": mm_claim("spinner_neck_half", 43.0, REC, "photos 13 and 14: tab ends 13 to 15 deg round from the blade"),
    "spinner_corner_r": mm_claim("spinner_corner_r", 9.0, ILL, "photos 13 and 14: rounded corners of the tabs"),
    "spinner_screw_back": mm_claim("spinner_screw_back", 18.0, REC, "photos 13 and 14: screws 15 to 22 mm ahead of the rim"),
    "spinner_screw_deg_1": scalar_claim("spinner_screw_deg_1", 16.5, "deg", REC, "photos 13 and 14: first screw round from each blade, in the tab"),
    "spinner_screw_deg_2": scalar_claim("spinner_screw_deg_2", 53.0, "deg", REC, "photos 13 and 14: second screw"),
    "spinner_screw_deg_3": scalar_claim("spinner_screw_deg_3", 90.0, "deg", REC, "photos 13 and 14: third screw, midway between the blades (10 in all)"),
    "spinner_screw_head": mm_claim("spinner_screw_head", 10.0, REC, "photos 13 and 14: low round heads"),
    "spinner_screw_dia": mm_claim("spinner_screw_dia", 4.8, ILL, "No. 10 screw"),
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
    "blade_angle_low_deg": scalar_claim(
        "blade_angle_low_deg",
        14.5,
        "deg",
        REC,
        "Hartzell Application Guide 159 p. 114 as quoted in the owner's accessories dossier (guide itself not opened): low stop at the 30 in station",
    ),
    "blade_angle_high_deg": scalar_claim(
        "blade_angle_high_deg",
        32.0,
        "deg",
        REC,
        "Hartzell Application Guide 159 p. 114 as quoted in the owner's accessories dossier (guide itself not opened): high stop at the 30 in station (range 31 to 33 deg)",
    ),
}

# Reconstructed Hartzell V8433N-7 constant-speed forged-aluminum blade stations:
# (radius_fraction, chord_mm, max_thickness_mm, blade_twist_deg) calibrated to A1_N8266P blade silhouette
# (round 88.8 mm shank at the clamp, ~155 mm mid-span chord, ~108 mm outer chord near white tip stripe).
PA24_BLADE_STATIONS: tuple[tuple[float, float, float, float], ...] = (
    (0.150, 88.8, 88.8, 44.0),
    (0.180, 89.5, 80.0, 41.0),
    (0.280, 128.0, 34.0, 33.0),
    (0.420, 152.0, 19.5, 28.0),
    (0.580, 156.0, 15.0, 23.5),
    (0.750, 142.0, 11.5, 19.5),
    (0.900, 114.0, 8.2, 16.5),
    (0.975, 84.0, 5.8, 15.0),
    (1.000, 48.0, 4.0, 14.5),
)

# Under the cowling (step 3B). Positions are engine axes, read through the solved cameras of N8266P photos A2 and A3.
_F27A = "Piper PA-24 IPC 752-464 (Mar 2009), Fig. 27A (Powerplant extract pp. 12-14)"

_SPIG = f"{_F27A} item 14, with Fig. 13B: the muffler shroud has two fresh-air inlets, two cabin-heat outlets and one for the defroster"
PA24_EXHAUST: dict[str, Claim] = {
    "pipe_od": mm_claim("pipe_od", 54.0, REC, f"{_F27A}; photo A3 through its solved camera, at the clamp ahead of the turn: 53 mm, drawn as 2-1/8 in tube"),
    "riser_od": mm_claim("riser_od", 38.1, REC, f"{_F27A}; photo A3: risers 55 to 60 pixels wide where the collector is 82, so 36 to 40 mm; drawn as 1-1/2 in tube"),
    "mid_od": in_claim("mid_od", 1.75, REC, f"{_F27A}; photo A3: between the second and third risers the pipe is 33 pixels wide where the risers are 29 and its rear end is 41, so 43 to 45 mm"),
    "widen_ahead": mm_claim("widen_ahead", 8.0, REC, f"{_F27A}; photo A3: the pipe is still narrow at 53 mm ahead of the third riser's port and full width at 8 mm ahead of it; drawn alike ahead of the second riser, and on the right side, where the shroud hides it"),
    "widen_len": mm_claim("widen_len", 45.0, REC, f"{_F27A}; the same reading"),
    "pipe_wall": mm_claim("pipe_wall", 1.2, ILL, f"{_F27A}; thin stainless tube"),
    "flange_t": mm_claim("flange_t", 6.0, ILL, f"{_F27A}; two-hole flange, Fig. 27A items 1 and 2"),
    "collector_z": mm_claim("collector_z", -181.0, REC, f"{_F27A}; photo A3: collector centre line at -176 to -181 from the first riser to the clamp; photo A2: -175 to -179 ahead of the right shroud"),
    "collector_y_fwd": mm_claim("collector_y_fwd", 378.0, REC, f"{_F27A}; photos A2 and A3: the risers hang straight below their own ports when their middle lines stand about 378 mm out; the intake pipes and primer lines need the outer end"),
    "collector_y_aft_left": mm_claim("collector_y_aft_left", 388.0, ILL, f"{_F27A}; drift outboard, to give the turn into the muffler its room (N8217P photo 04 shows the turn standing outboard)"),
    "collector_y_aft_right": mm_claim("collector_y_aft_right", 402.0, ILL, f"{_F27A}; further out than the left: photo A2 shows the shrouded stack passing outside the mount tube"),
    "collector_rise_dx": mm_claim("collector_rise_dx", 130.0, REC, f"{_F27A}; photo A3: the pipe starts to climb about 130 to 190 mm ahead of its turn"),
    "riser_stub": mm_claim("riser_stub", 36.0, REC, f"{_F27A}; photos A2 and A3: the risers drop straight for about 50 mm; the bend out to the collector starts inside this length"),
    "front_sweep_dx": mm_claim("front_sweep_dx", 80.0, REC, f"{_F27A}; photo A3 asks for 110 (left front riser); less, to stay 6 mm clear of cylinder 4's primer line"),
    "riser_sweep_dx": mm_claim("riser_sweep_dx", 60.0, REC, f"{_F27A}; photo A3: risers 4 and 6 turn aft more tightly than the front one"),
    "riser_join_dx": mm_claim("riser_join_dx", 60.0, REC, f"{_F27A}; photo A3: the second riser's weld ends about 80 to 110 mm behind its port"),
    "right_sweep_dx": mm_claim("right_sweep_dx", 67.0, REC, f"{_F27A}; photo A2 asks for about 65 on riser 3 and 100 on risers 1 and 5; less on those two, because our lower plug leads end where such pipes would pass"),
    "bend_r": mm_claim("bend_r", 92.0, REC, f"{_F27A}; photo A3: the front riser turns aft on a radius of about 90 to 110 mm; each bend takes what its legs leave room for"),
    "muffler_x": mm_claim("muffler_x", -961.0, REC, f"{_F27A}; photo A3: the turn stands 900 to 1,010 mm behind the crank face datum; set near the middle of that range"),
    "muffler_z": mm_claim("muffler_z", -142.0, REC, f"{_F27A}; photo A3: the pipe has climbed to about -138 at its turn"),
    "muffler_half_len": mm_claim("muffler_half_len", 282.0, ILL, f"{_F27A}; fills the space between the two turns; Fig. 27A gives proportions only"),
    "muffler_od": mm_claim("muffler_od", 112.0, ILL, f"{_F27A}; inside the shroud, Fig. 27A cutaway"),
    "shroud_od": mm_claim("shroud_od", 136.0, ILL, f"{_F27A}; loose-part photo 12: a quarter of its length"),
    "shroud_half_len": mm_claim("shroud_half_len", 222.0, ILL, f"{_F27A}; loose-part photo 12 proportions"),
    "fresh_spigot_od": in_claim("fresh_spigot_od", 3.0, DRV, f"{_SPIG}; hose 22502-18, Fig. 13B item 8, is 3 in inside"),
    "heat_out_od": in_claim("heat_out_od", 2.0, DRV, f"{_SPIG}; hoses 10525-76 and -84, Fig. 13B items 9 and 9a, are 2 in inside"),
    "defrost_spigot_od": mm_claim("defrost_spigot_od", 38.0, ILL, f"{_SPIG}; the small tube of Fig. 27A item 14, for the defroster hose 22502-05"),
    "fresh_right_root_y": mm_claim("fresh_right_root_y", -150.0, REC, f"{_SPIG}; the big elbow at the right end; photos 03 (N8217P) and A2: the hose from the right rear baffle comes down to it"),
    "fresh_right_x": mm_claim("fresh_right_x", -965.0, REC, f"{_SPIG}; open end of that spigot"),
    "fresh_right_y": mm_claim("fresh_right_y", -262.0, REC, f"{_SPIG}; open end of that spigot"),
    "fresh_right_z": mm_claim("fresh_right_z", -30.0, REC, f"{_SPIG}; open end of that spigot"),
    "fresh_left_root_y": mm_claim("fresh_left_root_y", 150.0, REC, f"{_SPIG}; on the front near the left end; photo A3: the hose from the left rear baffle comes down to it at about (-890, 270, -90)"),
    "fresh_left_x": mm_claim("fresh_left_x", -898.5, REC, f"{_SPIG}; open end of that spigot"),
    "fresh_left_y": mm_claim("fresh_left_y", 223.0, REC, f"{_SPIG}; open end of that spigot"),
    "fresh_left_z": mm_claim("fresh_left_z", -49.4, REC, f"{_SPIG}; open end of that spigot"),
    "heat_right_root_y": mm_claim("heat_right_root_y", -100.0, REC, f"{_SPIG}; on the front, inboard of the big elbow; photos 03 and A2: the hose leaves it forwards and loops back to the cabin box"),
    "heat_right_x": mm_claim("heat_right_x", -884.0, REC, f"{_SPIG}; open end of that spigot"),
    "heat_right_y": mm_claim("heat_right_y", -168.0, REC, f"{_SPIG}; open end of that spigot"),
    "heat_right_z": mm_claim("heat_right_z", -52.0, REC, f"{_SPIG}; open end of that spigot"),
    "heat_left_root_y": mm_claim("heat_left_root_y", 152.0, REC, f"{_SPIG}; high at the left end; photo A3: the hose starts at about (-950, 300, 5)"),
    "heat_left_x": mm_claim("heat_left_x", -966.0, REC, f"{_SPIG}; open end of that spigot"),
    "heat_left_y": mm_claim("heat_left_y", 252.0, REC, f"{_SPIG}; open end of that spigot"),
    "heat_left_z": mm_claim("heat_left_z", -2.0, REC, f"{_SPIG}; open end of that spigot"),
    "defrost_root_y": mm_claim("defrost_root_y", 40.0, REC, f"{_SPIG}; on top near the middle; Fig. 13B item 21 leaves the shroud there"),
    "defrost_x": mm_claim("defrost_x", -968.0, REC, f"{_SPIG}; open end of that spigot"),
    "defrost_y": mm_claim("defrost_y", 40.0, REC, f"{_SPIG}; open end of that spigot"),
    "defrost_z": mm_claim("defrost_z", -34.0, REC, f"{_SPIG}; open end of that spigot"),
    "tail_od": mm_claim("tail_od", 63.5, REC, f"{_F27A}; photo A1: 65 to 75 mm wide; drawn as 2-1/2 in tube"),
    "tail_y": mm_claim("tail_y", 205.0, REC, f"{_F27A}; photo A1: 200 to 230 mm left of the centre line"),
    "tail_bend_z": mm_claim("tail_bend_z", -430.0, REC, f"{_F27A}; loose-part photo 11: a gentle bend near the middle"),
    "tail_rake_dx": mm_claim("tail_rake_dx", 72.0, REC, f"{_F27A}; loose-part photo 11"),
    "tail_end_z": mm_claim("tail_end_z", -735.0, REC, f"{_F27A}; photo A1: about 100 mm below the cowl"),
    "tail_clamp_drop": mm_claim("tail_clamp_drop", 120.0, ILL, f"{_F27A}; Fig. 27A items 5 and 9"),
    "stack_clamp_x": mm_claim("stack_clamp_x", -800.0, REC, f"{_F27A}; photo A3: clamp on the left stack at -809 before the camera offset of about 15 mm"),
    "shroud_clamp_x_fwd": mm_claim("shroud_clamp_x_fwd", -690.0, ILL, f"{_F27A}; item 4, inside the stack shroud"),
    "shroud_clamp_x_aft": mm_claim("shroud_clamp_x_aft", -800.0, ILL, f"{_F27A}; item 4, inside the stack shroud"),
    "heat_shroud_od": mm_claim("heat_shroud_od", 98.0, REC, f"{_F27A}; photo A2: 96 mm across"),
    "heat_shroud_drop": mm_claim("heat_shroud_drop", 12.0, REC, f"{_F27A}; photo A2: the shroud's middle line stands at -182 to -195 where the pipe ahead of it stands at -175 to -179"),
    "heat_shroud_x_fwd": mm_claim("heat_shroud_x_fwd", -440.0, REC, f"{_F27A}; photo A2: front end at -409 on the plane of the rocker covers, where the covers themselves read true within 7 mm; about 30 mm less at the shroud's own distance"),
    "heat_shroud_y_end": mm_claim("heat_shroud_y_end", 312.0, ILL, f"{_F27A}; loose-part photo 13: the shroud turns a quarter circle and stops short of the muffler clamp"),
    "heat_spigot_od": mm_claim("heat_spigot_od", 50.8, ILL, f"{_F27A}; carburetor heat hose 10525-60, Fig. 24A item 44"),
}

# Middle lines of N8266P's exhaust pipes in photos A2 (right) and A3 (left): for each side the solved camera's place, and by cylinder the
# points where the sight lines cross the plane of the risers. How deep the pipe lies along its sight line is not seen.
STACKS_SEEN: dict[int, tuple[tuple[float, float, float], dict[int, tuple[tuple[float, float, float], ...]]]] = {
    1: ((691, 1992, 216), {  # xyz-ok: read from photo A3
        2: ((-335, 378, -133), (-361, 378, -153), (-396, 378, -168), (-429, 378, -176), (-498, 378, -181), (-594, 384, -178), (-639, 384, -177), (-717, 384, -179), (-799, 384, -181), (-866, 384, -169), (-918, 384, -151)),  # xyz-ok: read from photo A3
        4: ((-465, 378, -121), (-478, 378, -142), (-498, 378, -158)),  # xyz-ok: read from photo A3
        6: ((-630, 378, -102), (-643, 378, -130), (-662, 378, -146)),  # xyz-ok: read from photo A3
    }),
    -1: ((728, -1678, 339), {  # xyz-ok: read from photo A2
        1: ((-244, -378, -164), (-381, -384, -175), (-414, -384, -179)),  # xyz-ok: read from photo A2; further aft the shroud hides the pipe
        3: ((-310, -378, -118), (-324, -378, -137), (-348, -378, -155)),  # xyz-ok: read from photo A2
        5: ((-492, -378, -104), (-536, -378, -125), (-563, -378, -135)),  # xyz-ok: read from photo A2
    }),
}

_F26A = "Piper PA-24 IPC 752-464 (Mar 2009), Fig. 26A (Powerplant extract pp. 10-11)"
_F28 = "Piper PA-24 IPC 752-464 (Mar 2009), Fig. 28 (Powerplant extract pp. 15-16)"

PA24_BAFFLES: dict[str, Claim] = {
    "sheet_t": mm_claim("sheet_t", 1.2, ILL, f"{_F26A}; thin sheet, painted black on every photographed aircraft"),
    "side_y": mm_claim("side_y", 386.3, REC, f"{_F26A}; photos A2 and A3: the sheet lies close behind the flanges of the rocker covers and hides the heads"),
    "side_bottom_z": mm_claim("side_bottom_z", -46.0, REC, f"{_F26A}; photo A3: the foot of the side sheets at -33, -43 and -48, level with the foot of the rocker covers (-38); photo A2: -27 at the rear corner"),
    "rear_bottom_z": mm_claim("rear_bottom_z", -82.0, ILL, f"{_F26A}; inboard the rear sheets reach the foot of the cylinder heads"),
    "slot_corner_r": mm_claim("slot_corner_r", 22.0, DRV, f"{_F26A}; inside the corner of the rocker cover"),
    "seal_gap": mm_claim("seal_gap", 24.0, REC, f"{_F26A}; photos A2 and A3: 25 to 33 mm of red strip shows above the sheet with the doors open"),
    "seal_t": mm_claim("seal_t", 2.6, ILL, f"{_F26A}; fibre-faced rubber strip"),
    "seal_lean": mm_claim("seal_lean", 16.0, ILL, f"{_F26A}; the strip leans inboard under the closed cowl"),
    "front_end_x": mm_claim("front_end_x", -28.0, REC, f"{_F26A}; installation photo 14: the front side sheet runs on into the nose bowl, whose seam is at about -49"),
    "slot_half_w": mm_claim("slot_half_w", 70.5, DRV, f"{_F26A}; room round the rocker cover gasket, 68 mm each side of the cylinder"),
    "slot_top": mm_claim("slot_top", 88.4, DRV, f"{_F26A}; room over the rocker cover gasket, whose top is at 86"),
    "rear_x_left": mm_claim("rear_x_left", -693.5, REC, f"{_F26A}; photo A3: rear edge of the left side sheet at -699 to -705 before the camera offset of about 15 mm; it stands between the head of cylinder 6 and the mount"),
    "rear_x_right": mm_claim("rear_x_right", -655.0, REC, f"{_F26A}; photo A2: rear edge of the right side sheet at -620, less the camera offset of about 35 mm"),
    "rear_inner_y": mm_claim("rear_inner_y", 136.0, ILL, f"{_F26A}; between the crankcase and the mount eye"),
    "collar_y": mm_claim("collar_y", 302.0, REC, f"{_F26A}; photo A3: the hose leaves near the rear outer corner; Fig. 26A item 7"),
    "collar_z": mm_claim("collar_z", 62.0, REC, f"{_F26A}; photo A3: middle of the hose collar at 64; photo A2: 85 before the camera offset"),
    "collar_od": in_claim("collar_od", 3.0, DRV, f"{_F26A}; the hoses on them, 22502-18 and 10525-19 (Fig. 13B items 8 and 72), are 3 in inside"),
    "blast_od": in_claim("blast_od", 0.75, DRV, f"{_F26A}; the blast tube 22502-21 on it, Fig. 24A item 34 and 30B item 70, also fits the 3/4 in inlet of shroud 23107-00"),
    "blast_y": mm_claim("blast_y", 234.0, REC, f"{_F26A}; item 7: the smallest of the three holes, inboard of the hose collar: 55 mm by the sheet's own width, 120 mm by the collar's; taken where the tube passes between the collar and the engine mount"),
    "blast_z": mm_claim("blast_z", 57.0, REC, f"{_F26A}; as blast_y, 5 mm below the collar's middle"),
    "bracket_clear_y": mm_claim("bracket_clear_y", 236.0, ILL, f"{_F26A}; items 5 and 7 are cut away round the engine's upper mount bracket, which reaches 228 mm out"),
    "right_step_y": mm_claim("right_step_y", 250.0, REC, f"{_F26A}; photo A2: the inner part of the right rear sheet stands farther aft than the outer"),
    "centre_x": mm_claim("centre_x", -684.0, ILL, f"{_F26A}; ahead of the mount's upper cross tube"),
    "centre_bottom_z": mm_claim("centre_bottom_z", 182.0, ILL, f"{_F26A}; over the crankcase and housing"),
    "lip_x": mm_claim("lip_x", 14.0, DRV, f"{_F26A}; inner edge of the lip of nose bowl 22039-03 in this model"),
    "lip_z_0": mm_claim("lip_z_0", -219.0, DRV, f"{_F26A}; top of the lip of nose bowl 22039-03 in this model, 0 mm out"),
    "lip_z_150": mm_claim("lip_z_150", -211.0, DRV, f"{_F26A}; top of the lip of nose bowl 22039-03 in this model, 150 mm out"),
    "lip_z_300": mm_claim("lip_z_300", -177.0, DRV, f"{_F26A}; top of the lip of nose bowl 22039-03 in this model, 300 mm out"),
    "lip_z_350": mm_claim("lip_z_350", -143.0, DRV, f"{_F26A}; top of the lip of nose bowl 22039-03 in this model, 350 mm out"),
    "lip_stand": mm_claim("lip_stand", 9.5, ILL, f"{_F26A}; the front pieces land on top of the lip, whose metal is about 4 mm thick here"),
    "front_top_x_left": mm_claim("front_top_x_left", -134.0, DRV, f"{_F26A}; just ahead of the head of cylinder 2"),
    "front_top_x_right": mm_claim("front_top_x_right", -84.0, DRV, f"{_F26A}; just ahead of the head of cylinder 1"),
    "front_top_z": mm_claim("front_top_z", -74.0, REC, f"{_F26A}; installation photo 3: the front pieces rise to the lower fins of the front cylinders"),
    "lip_end_y": mm_claim("lip_end_y", 334.0, DRV, f"{_F26A}; the opening's lower lip in this model starts to turn up at about 350 mm out"),
    "tub_start": scalar_claim("tub_start", 0.72, "ratio", REC, f"{_F26A}; installation photos 2 and 3: the outer quarter of the front piece turns up"),
    "tub_rise": mm_claim("tub_rise", 62.0, REC, f"{_F26A}; installation photos 2 and 3: the turned-up end reaches the side sheet"),
    "front_bead_r": mm_claim("front_bead_r", 3.4, ILL, f"{_F26A}; rubber along the free edge"),
    "front_skin_gap": mm_claim("front_skin_gap", 14.0, ILL, f"{_F26A}; closed by the seal strip along the edge"),
    "pocket_y_left": mm_claim("pocket_y_left", 139.0, DRV, f"{_F26A}; clear of the starter"),
    "pocket_y_right": mm_claim("pocket_y_right", 165.0, DRV, f"{_F26A}; clear of the generator"),
    "pocket_floor_z": mm_claim("pocket_floor_z", -234.0, DRV, f"{_F26A}; under the generator pulley"),
    "pocket_floor_x": mm_claim("pocket_floor_x", -46.0, ILL, f"{_F26A}; installation photo 3: the floor under the generator and starter"),
    "rod_y": mm_claim("rod_y", 284.0, ILL, f"{_F26A}; Fig. 26A item 1, under the cylinders"),
    "rod_z": mm_claim("rod_z", -131.0, ILL, f"{_F26A}; Fig. 26A item 1"),
}

PA24_OIL_COOLER: dict[str, Claim] = {
    "core_w": mm_claim("core_w", 200.0, REC, f"{_F28}; installation photo 11: about 8 divisions of an inch ruler"),
    "core_h": mm_claim("core_h", 118.0, REC, f"{_F28}; installation photo 11"),
    "core_d": mm_claim("core_d", 48.0, ILL, f"{_F28}; installation photo 11, foreshortened"),
    "standoff": mm_claim("standoff", 8.0, ILL, f"{_F28}; spacers 86062-94"),
    "plate_w": mm_claim("plate_w", 256.0, REC, f"{_F28}; installation photo 13: about 1.45 times the cooler, less what the nose bowl leaves room for"),
    "plate_h": mm_claim("plate_h", 148.0, REC, f"{_F28}; installation photos 11 and 13"),
    "window_w": mm_claim("window_w", 158.0, REC, f"{_F28}; installation photo 3: window about 150 mm wide"),
    "window_h": mm_claim("window_h", 84.0, REC, f"{_F28}; installation photos 3 and 13"),
    "tilt_deg": scalar_claim("tilt_deg", 51.0, "deg", REC, f"{_F28}; installation photo 13: the grille looks 0.41 as high as wide head-on, 0.53 square-on, so tilted back at least 40 degrees; set parallel to the baffle it stands behind"),
    "centre_x": mm_claim("centre_x", -71.0, REC, f"{_F28}; installation photos 3 and 13: ahead of cylinder 2, behind the left front baffle"),
    "centre_y": mm_claim("centre_y", 276.0, REC, f"{_F28}; installation photo 13: 215 to 390 to port"),
    "centre_z": mm_claim("centre_z", -135.5, REC, f"{_F28}; installation photo 13: grille from -110 to -168"),
    "inner_foot_x": mm_claim("inner_foot_x", -270.0, ILL, f"{_F28}; on the sump flange"),
    "inner_foot_y": mm_claim("inner_foot_y", 160.0, ILL, f"{_F28}; on the sump flange"),
    "inner_foot_z": mm_claim("inner_foot_z", -160.0, ILL, f"{_F28}; on the sump flange"),
    "outer_foot_x": mm_claim("outer_foot_x", -157.0, ILL, f"{_F28}; on the left front side baffle"),
    "outer_foot_y": mm_claim("outer_foot_y", 383.0, ILL, f"{_F28}; on the left front side baffle"),
    "outer_foot_z": mm_claim("outer_foot_z", -49.0, ILL, f"{_F28}; on the left front side baffle"),
    "elbow_out_deg": scalar_claim("elbow_out_deg", 0.0, "deg", ILL, f"{_F28}; to port, under the oil filter and behind the left magneto, so that the hose can follow photo A3 (N8266P) up behind the left rear baffle"),
    "elbow_out_turn": scalar_claim("elbow_out_turn", 45.0, "deg", ILL, f"{_F28}; a 45 degree elbow: how far its arm turns off the port's own axis. No photograph shows this end; 90 degrees leaves the hose no way past the magneto's leads"),
    "elbow_out_reach": mm_claim("elbow_out_reach", 40.0, ILL, f"{_F28}; past the oil filter's base and the ignition leads' six-wire clip"),
    "elbow_in_deg": scalar_claim("elbow_in_deg", 0.0, "deg", REC, f"{_F28}; photo A3 (N8266P): the hose comes from inboard, high behind the rear baffle, and passes behind the mount's upper tube"),
    "elbow_in_turn": scalar_claim("elbow_in_turn", 45.0, "deg", ILL, f"{_F28}; a 45 degree elbow, as elbow_out_turn; a square one brings the hose out in front of the mount's upper tube"),
}

PA24_AIRBOX: dict[str, Claim] = {
    "top_z": mm_claim("top_z", -468.0, DRV, f"{_IPC24A}; top of the box, just under the carburetor bowl in this model"),
    "inlet_x": mm_claim("inlet_x", -417.3, DRV, f"{_IPC24A}; middle of the carburetor's air inlet flange in this model"),
    "inlet_z": mm_claim("inlet_z", -452.0, DRV, f"{_IPC24A}; face of the carburetor's air inlet flange in this model"),
    "flange_t": mm_claim("flange_t", 3.0, ILL, f"{_IPC24A}; plate under the carburetor"),
    "base_z": mm_claim("base_z", -548.0, ILL, f"{_IPC24A}; clear of the scoop and bottom cowl"),
    "box_half_w": mm_claim("box_half_w", 66.0, ILL, f"{_IPC24A}; installation photo 13: about as wide as the carburetor"),
    "box_x_fwd": mm_claim("box_x_fwd", -345.0, ILL, f"{_IPC24A}; ahead of the carburetor"),
    "box_x_aft": mm_claim("box_x_aft", -500.0, ILL, f"{_IPC24A}; behind the carburetor"),
    "throat_od": mm_claim("throat_od", 62.0, ILL, f"{_IPC24A}; carburetor air inlet"),
    "filter_x": mm_claim("filter_x", -94.0, DRV, f"{_IPC24A}; just behind filter plate 22416-02 in this model"),
    "filter_y": mm_claim("filter_y", 26.5, DRV, f"{_IPC24A}; in line with the scoop mouth"),
    "filter_z": mm_claim("filter_z", -427.0, DRV, f"{_IPC24A}; in line with the scoop mouth"),
    "filter_tilt_deg": scalar_claim("filter_tilt_deg", 17.7, "deg", DRV, f"{_IPC24A}; square to the scoop mouth"),
    "filter_half_w": mm_claim("filter_half_w", 88.0, ILL, f"{_IPC24A}; Fig. 24A items 36 and 42, inside the scoop mouth"),
    "filter_half_h": mm_claim("filter_half_h", 44.0, ILL, f"{_IPC24A}; Fig. 24A items 36 and 42, inside the scoop mouth"),
    "filter_depth": mm_claim("filter_depth", 42.0, ILL, f"{_IPC24A}; Fig. 24A item 36"),
    "heat_x": mm_claim("heat_x", -412.0, ILL, f"{_IPC24A}; Fig. 24A: hose 10525-60 joins the side of the box"),
    "heat_z": mm_claim("heat_z", -508.0, ILL, f"{_IPC24A}; Fig. 24A"),
    "heat_od": mm_claim("heat_od", 50.8, ILL, f"{_IPC24A}; hose 10525-60"),
}

PA24_COWLING: dict[str, Claim] = {
    "skin_t": mm_claim(
        "skin_t",
        2.5,
        ILL,
        f"{_IPC25} (SK928-11/-12/-13, 22857-02, 22039-03): watertight CAD aluminum cowling shell thickness (actual sheet ~0.040-0.050 in)",
    ),
    "nose_seam_x_local": mm_claim(
        "nose_seam_x_local",
        1020.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: seam between nose bowl and cowl (range 1005 to 1030 mm)",
    ),
    "mouth_center_y": mm_claim(
        "mouth_center_y",
        -14.5,
        REC,
        "the opening's upper edge runs round the spinner at an even distance (photos 14 to 17), so it is centred on the thrust line where that passes the lip (range -18 to -10 mm)",
    ),
    "hinge_y_aft": mm_claim(
        "hinge_y_aft",
        350.0,
        REC,
        "photos A2 and A3 (N8266P, doors open), cameras from the engine's rocker cover screws: rear corner of the door opening on the firewall 285 to 371 mm out. The bare top cowls (photos 20 to 22, loose part photos pp. 2 and 3) and closed photos 14, 16 and 17 read 265 to 330 mm; the open doors outrank them because the engine beside the edge gives the scale",
    ),
    "hinge_y_fwd": mm_claim(
        "hinge_y_fwd",
        360.0,
        REC,
        "photos A2 and A3 (N8266P, doors open): the hinge line meets the measured skin 360 to 367 mm out near the nose seam in both. Photos 13 to 17 of closed cowlings read 282 to 326 mm",
    ),
    "door_rail_z_aft": mm_claim(
        "door_rail_z_aft",
        -422.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: lower door edge at the firewall (range -455 to -345 mm: three aircraft disagree, section 4 of research/02)",
    ),
    "door_rail_z_fwd": mm_claim(
        "door_rail_z_fwd",
        -150.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: lower door edge at the seam (range -173 to -113 mm: three aircraft disagree, section 4 of research/02)",
    ),
    "latch_x_1": mm_claim(
        "latch_x_1",
        82.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: aft latch (range 70 to 95 mm)",
    ),
    "latch_x_2": mm_claim(
        "latch_x_2",
        538.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: middle latch (range 520 to 555 mm)",
    ),
    "latch_x_3": mm_claim(
        "latch_x_3",
        962.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: front latch, read at 980 mm and kept clear of the seam (range 950 to 990 mm)",
    ),
    "oil_plate_x_center": mm_claim(
        "oil_plate_x_center",
        625.0,
        REC,
        "bare top cowls of N8107P (photos 20 to 22) and of the eBay listing in the loose part photos (pp. 2 and 3), three views within 45 mm; the engine's oil filler neck 75737 stands at x 582, y 100 (range 600 to 660 mm)",
    ),
    "oil_plate_y_center": mm_claim(
        "oil_plate_y_center",
        101.0,
        REC,
        "bare top cowls of N8107P (photos 20 to 22) and of the eBay listing in the loose part photos (pp. 2 and 3): straight hinged edge at y 45, top of the arch at y 157 (range 95 to 108 mm)",
    ),
    "oil_plate_len": mm_claim(
        "oil_plate_len",
        130.0,
        REC,
        "bare top cowls of N8107P (photos 20 to 22) and of the eBay listing in the loose part photos (pp. 2 and 3): along the aircraft (range 118 to 142 mm)",
    ),
    "oil_plate_w": mm_claim(
        "oil_plate_w",
        112.0,
        REC,
        "bare top cowls of N8107P (photos 20 to 22) and of the eBay listing in the loose part photos (pp. 2 and 3): from the hinged edge to the top of the arch (range 103 to 120 mm)",
    ),
    "scoop_x_mouth": mm_claim(
        "scoop_x_mouth",
        1042.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: middle of the mouth (range 1030 to 1055 mm)",
    ),
    "scoop_mouth_w": mm_claim(
        "scoop_mouth_w",
        226.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: mouth inside the rolled lip (range 214 to 236 mm)",
    ),
    "scoop_mouth_h": mm_claim(
        "scoop_mouth_h",
        102.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: mouth inside the rolled lip (range 92 to 110 mm)",
    ),
    "scoop_center_z": mm_claim(
        "scoop_center_z",
        -434.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: middle of the mouth (range -445 to -425 mm)",
    ),
    "cabin_inlet_x": mm_claim(
        "cabin_inlet_x",
        640.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: front of the spout; its middle reads x=602 mm (range 615 to 660 mm)",
    ),
    "cabin_inlet_y": mm_claim(
        "cabin_inlet_y",
        267.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: both inlets (range 255 to 280 mm)",
    ),
    "cabin_inlet_w": mm_claim(
        "cabin_inlet_w",
        54.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: photo 15 (range 48 to 62 mm)",
    ),
    "cabin_inlet_h": mm_claim(
        "cabin_inlet_h",
        29.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: photo 15 (range 25 to 36 mm)",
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
        290.0,
        REC,
        f"{_COWL_V2} p. 5 and photo 25_N8107P, camera fitted to the bottom cowl's own rails: half width of the cooling-air exit at the firewall edge (range 270 to 305 mm)",
    ),
    "cooling_exit_corner_r": mm_claim(
        "cooling_exit_corner_r",
        80.0,
        REC,
        "photos 24 and 25 of N8107P: large round corner where the exit meets the gear opening's step (range 55 to 105 mm)",
    ),
    "vent_blister_x": mm_claim(
        "vent_blister_x",
        40.0,
        REC,
        "photo 25 of N8107P: middle of the vent hole behind the small starboard blister; also seen on N8333P, photo 18 (range 20 to 60 mm)",
    ),
    "vent_blister_y": mm_claim(
        "vent_blister_y",
        -350.0,
        REC,
        "photo 25 of N8107P, as above; starboard only (range -375 to -330 mm)",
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
    "nose_seam_center_y": mm_claim(
        "nose_seam_center_y",
        -22.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: middle of the seam, to starboard like the spinner it follows (range -30 to -12 mm)",
    ),
    "lip_crest_x": mm_claim(
        "lip_crest_x",
        1126.0,
        REC,
        "upper lip's front edge, on the opening's middle line: 4 mm behind the spinner rim, from the gap seen in photos 14, 16, 17 and on D-EHHO; N8266P (A2) shows about 12 mm (range 1118 to 1128 mm)",
    ),
    "lip_crest_low_x": mm_claim(
        "lip_crest_low_x",
        1114.0,
        REC,
        "lower lip's front, leaning back a little from the upper one: photos 13 and 16 allow it; D-EHHO would rather have it further forward (range 1095 to 1126 mm)",
    ),
    "lip_square_deg": scalar_claim(
        "lip_square_deg",
        3.2,
        "deg",
        REC,
        "the lip faces the propeller: square to the thrust line, even spinner gap to port and starboard, and photos 16 and 17, from opposite sides, both fit better with it. Against it: on D-EHHO and N7669P the eyes' outer ends sit about 15 mm from where it puts them (range 0 to 4 deg)",
    ),
    "lip_inner_x": mm_claim(
        "lip_inner_x",
        1091.0,
        REC,
        "where the thick part of the lip has rolled inside, 35 mm behind its front (range 25 to 45 mm behind)",
    ),
    "lip_run_top": mm_claim(
        "lip_run_top",
        36.0,
        REC,
        "photos 10 and 13 show the upper lip turning straight back inside but not where it ends; it stops ahead of the governor's cover (range 20 to 45 mm)",
    ),
    "lip_run_low": mm_claim(
        "lip_run_low",
        8.0,
        REC,
        "the lower lip's skin stops just behind the roll, ahead of the generator pulley; no photograph shows where (range 5 to 25 mm)",
    ),
    "lip_joint_y": mm_claim(
        "lip_joint_y",
        277.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: rivet line each side of the separate upper lip (range 268 to 285 mm)",
    ),
    "scoop_center_y": mm_claim(
        "scoop_center_y",
        20.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: middle of the scoop mouth (range 5 to 30 mm)",
    ),
    "scoop_lip_r": mm_claim(
        "scoop_lip_r",
        2.6,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: thin edge of the scoop mouth (range 2 to 5 mm)",
    ),
    "scoop_flange_w": mm_claim(
        "scoop_flange_w",
        16.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: flat edge with one row of screws (range 12 to 22 mm)",
    ),
    "chin_sweep": Claim(
        "chin_sweep",
        0.72,
        "ratio",
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: how early the chin sweeps up ahead of the seam; 1 is a plain quarter ellipse (range 0.6 to 0.85)",
    ),
    "scoop_lean": Claim(
        "scoop_lean",
        0.32,
        "ratio",
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: lean of the scoop mouth, mm of x per mm of z (range 0.25 to 0.4)",
    ),
    "hinge_barrel_dia": mm_claim(
        "hinge_barrel_dia",
        4.8,
        REC,
        "photos 13, 14 and A4: thin piano hinge lying almost flush along the top of the side doors (range 4 to 6 mm)",
    ),
    "latch_w": mm_claim("latch_w", 20.0, REC, "photos 13, 14 and A4: flat strap latch across the lower door edge (range 16 to 24 mm)"),
    "latch_len": mm_claim("latch_len", 84.0, REC, "photos 13, 14 and A4: strap plus its catch (range 70 to 95 mm)"),
    # What stiffens the cowling inside (pa24_cowl_inner.py)
    "filter_opening_share": scalar_claim("filter_opening_share", 0.86, "ratio", ILL, "Oval filter 460 632 shows through the plate at the scoop's mouth (IPC Fig. 24A items 36, 42)"),
    "inner_sheet_t": mm_claim("inner_sheet_t", 1.3, ILL, "Loose-part photos 1 to 6 and photos A2, A3; plain folded sheet, thickness not measured"),
    "inner_frame_w": mm_claim("inner_frame_w", 24.0, ILL, "Photos A2 and A3; frame round the inside of each open door"),
    "inner_frame_top_z": mm_claim("inner_frame_top_z", 40.0, ILL, "Front end of the door frame stops below the baffle's seal strip"),
    "inner_rail_w": mm_claim("inner_rail_w", 24.0, ILL, "Photos A2 and A3; the rail along the bottom cowl's upper edge"),
}

PA24_COWL_CURVES: dict[str, tuple[tuple[float, ...], ...]] = {
    # Half sections (y, z) from the top centre to the bottom centre, airframe-local mm; mirrored for starboard.
    "firewall": ((0, 244), (150, 240), (225, 235), (289, 223), (355, 198), (399, 172), (454, 133), (493, 87), (517, 20), (526, -60), (524, -150),
                 (518, -260), (509, -350), (499, -439), (484, -505), (420, -560), (330, -600), (200, -624), (0, -632)),
    "middle": ((0, 228), (140, 223), (210, 214), (270, 200), (376, 157), (436, 117), (480, 55), (505, -25), (512, -110), (505, -210),
                 (490, -300), (470, -375), (438, -450), (380, -515), (300, -560), (180, -589), (0, -599)),
    "seam": ((0, 207), (150, 196), (297, 152), (361, 121), (413, 76), (448, 34), (464, -20), (467, -75), (461, -125), (446, -175),
             (413, -230), (367, -276), (290, -330), (190, -370), (0, -395)),
    # Inner edge of the cooling opening, about its own centre: an arch over the spinner between two low eyes.
    "opening": ((0, 178), (46.1, 171.9), (89, 154.2), (125.9, 125.9), (147, 102.5), (167, 83), (190, 68.5), (218, 58.5), (250, 52), (285, 45),
               (325, 34), (353, 12), (373, -19), (381, -52), (378, -82), (366, -117), (340, -148), (303, -173), (258, -191), (199, -204),
               (130, -212), (0, -218)),
    # Front crest of the rolled lip, about the opening's centre: an edge that follows the spinner, about 42 mm outside the opening elsewhere.
    "crest": ((0, 184.5), (57, 175.5), (103.2, 153), (132.7, 128.2), (153, 111.5), (176, 100), (204, 93.5), (236, 90.5), (268, 88), (300, 82.5),
             (345, 67), (385, 36), (411, -4), (424, -50), (421, -92), (406, -136), (376, -177), (332, -208), (277, -231), (210, -246), (120, -255),
             (0, -259)),
    # Height of the skin over the centreline (x, z).
    "crown": ((0, 244), (250, 249), (453, 246), (704, 237), (886, 227), (972, 216.5), (1020, 208)),
    # Height of the skin under the centreline (x, z), as if the scoop were not there.
    "keel": ((0, -636), (250, -636), (510, -618), (654, -590), (800, -533), (900, -476), (1020, -397)),
    # Extra room on the port side (x, mm). No photograph pins the width between the middle and seam sections; cylinder no. 2's
    # rocker cover does, because it has to fit. It starts at the firewall so that the side stays one straight line, no bulge (section 5 of research/02_propeller_and_cowling.md).
    "port_flank": ((0, 0), (250, 6), (510, 12), (700, 17), (820, 19), (900, 17), (960, 9), (1020, 0)),
    # Thin edge of scoop 23134-00 in plan (x, y), from the front middle to the tail, port half; from its row of screws.
    "scoop_edge": ((1100, 0), (1097, 90), (1090, 155), (1073, 203), (1045, 224), (1005, 230), (945, 219), (833, 192), (745, 155), (690, 108), (662, 55), (654, 0)),
}

ALL_CLAIMS: dict[str, Claim] = {
    **{f"datum.{k}": v for k, v in PA24_AIRFRAME_DATUMS.items()},
    **{f"firewall.{k}": v for k, v in PA24_FIREWALL.items()},
    **{f"mount.{k}": v for k, v in PA24_ENGINE_MOUNT.items()},
    **{f"shock.{k}": v for k, v in PA24_SHOCK_MOUNTS.items()},
    **{f"propeller.{k}": v for k, v in PA24_PROPELLER.items()},
    **{f"cowling.{k}": v for k, v in PA24_COWLING.items()},
    **{f"exhaust.{k}": v for k, v in PA24_EXHAUST.items()},
    **{f"baffles.{k}": v for k, v in PA24_BAFFLES.items()},
    **{f"oil_cooler.{k}": v for k, v in PA24_OIL_COOLER.items()},
    **{f"airbox.{k}": v for k, v in PA24_AIRBOX.items()},
}

_F13B = "Piper PA-24 IPC 752-464 (Mar 2009), Fig. 13B (systems extract pp. 16-19)"

PA24_AIR_HOSES: dict[str, Claim] = {
    "wall": mm_claim("wall", 1.6, ILL, f"{_F13B}; two-ply orange hose, as on N8266P and N8217P"),
    "rib": mm_claim("rib", 1.3, ILL, "photos A2 and A3 (N8266P): the wire spiral stands out as ribs"),
    "rib_pitch": mm_claim("rib_pitch", 9.0, REC, "photo 03 (N8217P): 28 to 34 ribs show along the 14 in hose"),
    "overlap": mm_claim("overlap", 20.0, ILL, f"{_F13B}; how far a hose is pushed over its spigot"),
    "clamp_w": mm_claim("clamp_w", 12.0, ILL, "photos A2 and A3: worm-drive clamps"),
    "clamp_back": mm_claim("clamp_back", 11.0, ILL, "photos A2 and A3: a clamp stands over the spigot, close to the end of the hose"),
    "cabin_tube_od": in_claim("cabin_tube_od", 2.0, DRV, f"{_F13B} item 3: the hose on tube 21932-00 is 2 in inside"),
    "scoop_hole_back": mm_claim("scoop_hole_back", 100.0, DRV, "middle of the hole that the scoop's bore makes in the belly skin"),
    "scoop_hole_lift": mm_claim("scoop_hole_lift", 5.8, DRV, "from the outside of the belly to the foot of the tube, which stands just clear of the curved skin"),
    "scoop_tube_run": mm_claim("scoop_tube_run", 66.0, ILL, f"{_F13B} item 2: a short funnel that turns the air aft"),
    "scoop_tube_rise": mm_claim("scoop_tube_rise", 54.0, ILL, f"{_F13B} item 2: height of the funnel"),
    "scoop_foot_w": mm_claim("scoop_foot_w", 66.0, ILL, f"{_F13B} item 2: oval foot over the hole"),
    "scoop_foot_l": mm_claim("scoop_foot_l", 62.0, ILL, f"{_F13B} item 2: oval foot over the hole"),
}

# Points each hose passes between its two ends, in engine axes. Reconstructed: written by scripts/fit_pa24_air_hoses.py.
HOSE_POINTS: dict[str, tuple[tuple[float, float, float], ...]] = {
    "fresh_right": ((-761.6, -329.6, 54.5), (-797.1, -367.3, 40.3), (-893.1, -381.4, 13.2)),  # xyz-ok: fitted path, scripts/fit_pa24_air_hoses.py
    "fresh_left": ((-786.6, 300.5, 57.2), (-857.0, 267.7, 16.7)),  # xyz-ok: fitted path, scripts/fit_pa24_air_hoses.py
    "heat_right": ((-816.4, -254.6, -46.6), (-821.7, -348.0, -75.0), (-870.5, -474.2, -95.6)),  # xyz-ok: fitted path, scripts/fit_pa24_air_hoses.py
    "heat_left": ((-935.1, 348.3, 2.9), (-935.9, 402.9, -53.3)),  # xyz-ok: fitted path, scripts/fit_pa24_air_hoses.py
    "carb": ((-472.2, -302.6, -374.2), (-410.0, -190.0, -480.0)),  # xyz-ok: fitted path, scripts/fit_pa24_air_hoses.py
    "blast": ((-778.7, 232.0, -20.6), (-806.9, 217.5, -70.9), (-821.0, 198.8, -92.1)),  # xyz-ok: fitted path, scripts/fit_pa24_air_hoses.py
    "fresh_air_right": ((-702.3, -316.0, -433.8), (-819.9, -440.0, -390.0)),  # xyz-ok: fitted path, scripts/fit_pa24_air_hoses.py
    "fresh_air_left": ((-756.4, 277.1, -401.2), (-833.2, 391.0, -359.4)),  # xyz-ok: fitted path, scripts/fit_pa24_air_hoses.py
    "defrost": ((-1004.9, 111.5, 46.3), (-990.9, 195.1, 100.7), (-885.3, 188.1, 175.4), (-932.2, 75.5, 203.1)),  # xyz-ok: fitted path, scripts/fit_pa24_air_hoses.py
}


# --- Step 4B: ignition leads ------------------------------------------------------------------------------------------

_A23 = "photos A2 and A3 (N8266P, doors open)"
PA24_IGNITION_LEADS: dict[str, Claim] = {
    "cross_x": mm_claim("cross_x", -790.0, REC, "the six lower leads' clamp, moved forward and down from the bare engine's place to clear oil line 21593-00"),
    "cross_z": mm_claim("cross_z", -186.0, REC, "as cross_x"),
    "cross_down_right": mm_claim("cross_down_right", 86.0, REC, "o540/harness_routes.py UNDER_FUEL_PUMP: where the right magneto's leads come down"),
    "cross_down_left": mm_claim("cross_down_left", 125.0, REC, "o540/harness_routes.py UNDER_FUEL_PUMP: outboard of the fuel pump"),
    "cross_level_right": mm_claim("cross_level_right", 34.0, REC, "o540/harness_routes.py UNDER_FUEL_PUMP"),
    "cross_level_left": mm_claim("cross_level_left", 104.0, REC, "o540/harness_routes.py UNDER_FUEL_PUMP"),
    "cross_slant_end": mm_claim("cross_slant_end", -56.0, REC, "o540/harness_routes.py UNDER_FUEL_PUMP"),
    "cross_lean_right": scalar_claim("cross_lean_right", 30.0, "deg", REC, "o540/harness_routes.py SLANT_DEG: how far the right magneto's leads lean inboard on their way down"),
    "cross_lean_left": scalar_claim("cross_lean_left", -24.0, "deg", REC, "the left magneto's lean back outboard below their knee, behind the air inlet of the fuel pump's shroud"),
    "cross_shroud_end": mm_claim("cross_shroud_end", -128.0, REC, "how low the left magneto's lower leads come straight down, to pass behind the air inlet of the fuel pump's shroud 23107-00 and its tube"),
    "cross_layer_near": mm_claim("cross_layer_near", -880.0, REC, "as cross_shroud_end: how far aft they come down, between that inlet and the muffler's shroud"),
    "cross_knee": mm_claim("cross_knee", -42.0, REC, "as cross_shroud_end: where they start to slant forward, below the upper leads' own caps"),
    "cross_knee_lean": scalar_claim("cross_knee_lean", 32.0, "deg", REC, "as cross_knee: how far they lean inboard down to there, past the upper leads"),
    "cross_far_lower": mm_claim("cross_far_lower", 16.0, REC, "as cross_shroud_end: the two farther aft turn forward this much lower, so that the third passes over them"),
    "cross_layer_far": mm_claim("cross_layer_far", -882.0, REC, "as cross_layer_near"),
    "spread_length": mm_claim("spread_length", 90.0, ILL, "from the clamp to where three leads run as one round bundle"),
    "cover_y": mm_claim("cover_y", 402.0, M, f"{_A23}: the lower leads' clips stand 400 to 405 out, below the rocker covers"),
    "cover_z": mm_claim("cover_z", -54.0, REC, f"{_A23}: clips read at -21 to -46 on the right; hung from the cover's lowest screw at -31"),
    "cover_lead_in": mm_claim("cover_lead_in", 40.0, ILL, "straight run behind the rear cover's clip"),
    "clip_hold": mm_claim("clip_hold", 10.0, ILL, "a lead leaves the bundle just ahead of its own cover's clip"),
    "loop_ahead": mm_claim("loop_ahead", 45.0, ILL, f"{_A23}: each lower lead loops down and back to its plug"),
    "loop_y": mm_claim("loop_y", 418.0, ILL, f"{_A23}: as loop_ahead"),
    "loop_z": mm_claim("loop_z", -107.0, ILL, f"{_A23}: as loop_ahead"),
    "gather_x": mm_claim("gather_x", -908.0, ILL, "where the upper leads' trunk starts behind the magneto cap"),
    "gather_length": mm_claim("gather_length", 70.0, ILL, "along the trunk to where the three upper leads run together"),
    "ferrule_straight": mm_claim("ferrule_straight", 32.0, ILL, "straight inside the ferrule at the magneto cap"),
    "cap_straight": mm_claim("cap_straight", 72.0, ILL, "straight out of the magneto cap"),
    "hole_straight": mm_claim("hole_straight", 14.0, ILL, "straight run each side of the baffle's grommet"),
    "hole_y": mm_claim("hole_y", 360.0, REC, "photo A2: the right upper leads climb the rear sheet outboard of the hose collar, at y 340 and z 32, and go in above it"),
    "hole_z": mm_claim("hole_z", 111.0, REC, "as hole_y; the hole itself is hidden in both photos"),
    "hole_dia": mm_claim("hole_dia", 17.0, ILL, "hole for a rubber grommet that takes three 5 mm leads"),
    "run_after": mm_claim("run_after", 82.0, ILL, "from the rear sheet to where the upper leads run straight"),
    "run_y": mm_claim("run_y", 317.0, REC, "over the cylinder heads, inboard of the top plugs; hidden in every photo"),
    "run_z": mm_claim("run_z", 124.0, REC, "as run_y"),
    "upper_leave_right": mm_claim("upper_leave_right", 62.0, ILL, "how far behind its elbow an upper lead leaves the bundle"),
    "upper_leave_left": mm_claim("upper_leave_left", 75.0, ILL, "as upper_leave_right"),
    "tie_upper_1": mm_claim("tie_upper_1", 150.0, ILL, "along the bundle from the magneto; the bag 01P19762-4-17 has twelve 76734 straps"),
    "tie_upper_2": mm_claim("tie_upper_2", 330.0, ILL, "as tie_upper_1"),
    "tie_lower_1": mm_claim("tie_lower_1", 130.0, ILL, "along the bundle from the six-wire clamp"),
    "tie_lower_2": mm_claim("tie_lower_2", 260.0, ILL, "as tie_lower_1"),
    "tie_between": mm_claim("tie_between", 90.0, ILL, "behind the middle cylinder's plug: a strap on the two leads left"),
    "elbow_turn_right": scalar_claim("elbow_turn_right", 35.0, "deg", ILL, "an elbow end: a straight one does not leave room for the lead's bend inside the side sheet. No photo shows the top plugs"),
    "elbow_turn_left": scalar_claim("elbow_turn_left", -15.0, "deg", ILL, "as elbow_turn_right; the cowl stands closer over the left plugs, so these lie flatter"),
    "elbow_reach": mm_claim("elbow_reach", 7.0, ILL, "from the plug's tip to the middle of the elbow: a low elbow, because the closed left door stands 14 mm off the tip of plug 2"),
    "elbow_od": mm_claim("elbow_od", 9.7, ILL, "as the straight end's ferrule in families/lycoming_parallel_valve/placement.py"),
    "elbow_out": mm_claim("elbow_out", 16.0, ILL, "from the middle of the elbow to where the lead leaves it"),
}

# Points the middle of each bundle passes, as (x, outboard, z). Reconstructed: written by scripts/fit_pa24_ignition_leads.py.
LEAD_TRUNKS: dict[str, tuple[tuple[float, float, float], ...]] = {
    "upper_right": ((-928.9, 149.3, 15.6), (-920.1, 192.0, 13.8), (-812.5, 277.2, -8.0), (-728.6, 356.2, 2.2), (-714.6, 373.9, 59.6)),  # xyz-ok: fitted path, scripts/fit_pa24_ignition_leads.py
    "upper_left": ((-923.2, 131.2, 26.3), (-901.3, 181.9, 69.2), (-810.2, 237.6, 14.0), (-770.3, 292.1, -17.1), (-722.4, 375.9, -2.0), (-741.6, 383.4, 43.0)),  # xyz-ok: fitted path, scripts/fit_pa24_ignition_leads.py
    "lower_right": ((-767.2, 82.9, -180.4), (-764.2, 250.4, -120.4), (-715.0, 350.0, -70.0)),  # xyz-ok: fitted path, scripts/fit_pa24_ignition_leads.py
    "lower_left": ((-762.2, 181.5, -182.2), (-760.6, 263.3, -125.5), (-717.4, 350.2, -71.9)),  # xyz-ok: fitted path, scripts/fit_pa24_ignition_leads.py
}

# How the three leads stand round their trunk: the rear cylinder's from straight up, in degrees, and which way round the other two follow.
# Reconstructed: chosen so that no two leads touch where they join and leave the bundle.
LEAD_PLACES: dict[str, tuple[float, int]] = {"upper_right": (60.0, 1), "upper_left": (240.0, 1), "lower_right": (220.0, -1), "lower_left": (260.0, -1)}

_IPC29 = "PA-24 parts catalogue 752-464 Fig. 29, serial 24-2299 and up"
_IPC30 = "PA-24 parts catalogue 752-464 Fig. 30B, serial 24-2299 and up"
_PUMPS = "The mount's lower right strap has two bolt holes that face ahead (photo AWI_21497-38); the pair is bolted to its front. Sight lines of installation photos 12 and 14 (N6494P, an earlier aircraft) put the inboard fitting 20 mm and the outboard one 60 mm from this; there the pair stands more square across, so its angle here is an assumption"

# Step 4C: control cables, fuel hoses, oil breather and drain. See research/06_cables_and_lines.md.
PA24_LINES: dict[str, Claim] = {
    "cable_od": mm_claim("cable_od", 6.4, ILL, f"{_IPC29}: sheath of the engine control cables, 1/4 in"),
    "tach_od": mm_claim("tach_od", 7.5, ILL, f"{_IPC29}: the tachometer's drive cable, drawn but not numbered"),
    "cable_bend": mm_claim("cable_bend", 60.0, ILL, "least bend of a control cable here"),
    "oil_od": mm_claim("oil_od", 26.0, REC, "photo A3 (N8266P): 26 mm across, through the solved camera; fits a size 8 hose in fire sleeve (Fig. 28 lists size 8 elbows)"),
    "oil_bend": mm_claim("oil_bend", 117.3, D, "Danfoss Aeroquip 303-8 product page: least bend 4.620 in; the bend in photo A3 measures about 145 mm"),
    "hose_od": mm_claim("hose_od", 17.0, ILL, f"{_IPC30}: hoses 17766 are size 6; photos A2, A3 and 14 show them in orange fire sleeve, whose size is judged by eye"),
    "hose_bend": mm_claim("hose_bend", 63.5, DRV, "least bend of a size 6 aircraft-type fuel hose, 2.5 in (Danfoss Aeroquip FCA0603); a stiffer size 6 hose needs more"),
    "pressure_od": mm_claim("pressure_od", 17.0, REC, f"{_IPC30} item 14: fuel pressure hose 17766-43; photo A2 (N8266P): both orange hoses at the firewall's upper right measure 17 to 18 in their fire sleeve"),
    "pressure_bend": mm_claim("pressure_bend", 50.8, DRV, "least bend of a size 4 hose of the same series, 2 in (Danfoss Aeroquip FCA0403)"),
    "manifold_od": mm_claim("manifold_od", 10.5, REC, "photo A2 (N8266P): thin dark hose with a blue end at the upper of the three firewall fittings, 10 to 11 across"),
    "manifold_tube_od": mm_claim("manifold_tube_od", 6.35, REC, "photo A3 (N8266P): grey tube over the left rear rocker cover, 5 to 7 across, taken as 1/4 in tube"),
    "manifold_tube_bend": mm_claim("manifold_tube_bend", 14.3, REC, "photo A3: one tight bend at the tube's upper front corner; 9/16 in is the usual bender's radius for 1/4 in tube"),
    "fuel_tube_od": mm_claim("fuel_tube_od", 9.525, DRV, f"{_IPC30} item 24: rigid line 23317-00 between size 6 (3/8 in) fittings"),
    "fuel_tube_bend": mm_claim("fuel_tube_bend", 24.0, ILL, "usual bend of a 3/8 in aluminium tube, 15/16 in"),
    "breather_od": mm_claim("breather_od", 19.05, ILL, "Fig. 24A items 19 to 21: tubes 22495-00 and 22494-00 in moulded elbows 21459-00, which also go over the 71651 fitting"),
    "breather_bend": mm_claim("breather_bend", 34.0, ILL, "bend of the breather tubes and elbows"),
    "drain_tube_len": mm_claim("drain_tube_len", 137.2, DRV, "Fig. 24A item 33: tube 13586-54; the dash number read as tenths of an inch"),
    "drain_tube_od": mm_claim("drain_tube_od", 12.7, ILL, "Fig. 24A item 33, over the nipple of valve 14184-00"),
    "pump_x": mm_claim("pump_x", -830.0, REC, f"electric fuel pumps 481 666, middle of the pair. {_PUMPS}"),
    "pump_y": mm_claim("pump_y", -256.6, REC, "as pump_x"),
    "pump_z": mm_claim("pump_z", -493.0, REC, "as pump_x"),
    "pump_turn_deg": scalar_claim("pump_turn_deg", -26.497, "deg", REC, "how far the pair is turned from square across the aircraft: along the strap"),
    "pump_od": mm_claim("pump_od", 38.0, ILL, "photo 12 and Fig. 30B item 71: two round cans side by side; the largest that fits with both tees between the two tubes in front of the strap"),
    "pump_h": mm_claim("pump_h", 112.0, ILL, "as pump_od"),
    "pump_pitch": mm_claim("pump_pitch", 40.0, ILL, "as pump_od"),
    "pump_tee_out": mm_claim("pump_tee_out", 49.0, REC, "as pump_od; photo 12 shows the tees wider apart, about 130 mm"),
    "supply_y": mm_claim("supply_y", -237.0, ILL, f"{_IPC30} items 54, 62 and 63: the fuel strainer's elbow comes through the firewall beside the pumps; its place is in no photo. Airframe axes"),
    "supply_z": mm_claim("supply_z", -395.0, ILL, "as supply_y"),
    "breather_end_x": mm_claim("breather_end_x", -1000.0, ILL, "Fig. 24A item 21 and photo 4: the breather goes down the right side by the firewall; it must end in an opening of the belly"),
    "breather_end_y": mm_claim("breather_end_y", -190.0, ILL, "as breather_end_x"),
    "breather_end_z": mm_claim("breather_end_z", -600.0, ILL, "as breather_end_x"),
    "mixture_turn_deg": scalar_claim("mixture_turn_deg", 46.0, "deg", ILL, "the mixture lever clamps on its stem in any place; turned from the bare engine's so that a cable from the firewall moves it"),
    "outlet_tee_deg": scalar_claim("outlet_tee_deg", 240.0, "deg", REC, f"{_IPC30} items 28 and 68: which way the tee in the engine pump's outlet is screwed round; chosen for the room beside the magneto leads"),
    "primer_tee_shift": mm_claim("primer_tee_shift", 15.0, REC, "the left primer tee of the bare engine (dossier 16 of the O-540-A4E5) stands in the mount's lower left leg; moved forward along its line"),
    "primer_5_turn_deg": scalar_claim("primer_5_turn_deg", -31.0, "deg", REC, "the clamp that holds cylinder 5's primer line, turned round its intake pipe to clear the carburetor heat shroud on the right stack"),
    "inlet_elbow_deg": scalar_claim("inlet_elbow_deg", 120.0, "deg", REC, "as outlet_tee_deg: the elbow in the engine pump's inlet looks down and back, toward the electric pumps"),
    "rod_od": mm_claim("rod_od", 4.8, ILL, f"{_IPC29}: threaded end of a control cable, 3/16 in"),
    "ferrule_od": mm_claim("ferrule_od", 9.5, ILL, f"{_IPC29}: swivel tube at the end of a control cable"),
    "ferrule_len": mm_claim("ferrule_len", 44.0, ILL, "as ferrule_od"),
}

# Places on N8266P's two oil hoses, from photo A3 through its solved camera. The photograph gives the ray; how far out along it is taken from
# the baffle hose that the return hose lies on, and for the other hose from the plane 320 mm left of the middle.
LINES_SEEN: dict[str, tuple[tuple[float, float, float], ...]] = {
    "oil_in": ((-878, 262, 109), (-862, 330, 71), (-863, 355, 11), (-862, 345, -48), (-819, 320, -113), (-759, 300, -160)),  # xyz-ok: read from photo A3
    "oil_out": ((-885, 320, 28), (-899, 320, -37), (-897, 320, -70), (-882, 320, -101), (-867, 320, -126), (-830, 320, -155)),  # xyz-ok: read from photo A3
}

# Corners of each line between its two ends. Reconstructed: written by scripts/fit_pa24_lines.py.
LINE_POINTS: dict[str, tuple[tuple[float, float, float], ...]] = {
    "governor": ((-118.1, 118.3, 3.9), (-161.4, 132.6, -77.6), (-257.9, 157.2, -98.7), (-784.9, 138.8, -72.0), (-999.7, -26.8, -21.7), (-1076.8, -34.4, -25.0)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "throttle": ((-603.5, -84.0, -397.3), (-740.5, -85.6, -278.2), (-930.5, -85.0, -53.9), (-1069.4, -79.6, -55.5)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "mixture": ((-666.3, -35.4, -393.3), (-717.0, -34.1, -341.7), (-930.5, -57.1, -50.1), (-1007.0, -69.6, -37.9), (-1069.3, -79.6, -46.5)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "carb_heat": ((-486.5, 87.0, -500.0), (-836.0, 109.9, -203.0), (-879.4, 99.5, -151.9), (-891.2, 42.9, -78.4), (-992.4, -5.7, -53.7), (-1066.3, -6.2, -50.5)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "tach": ((-815.7, 0.0, 114.3), (-1059.3, -20.4, 164.0)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "breather": ((-898.6, 35.0, 140.0), (-1053.8, 26.0, -30.3), (-1025.0, -113.4, -383.3), (-1000.0, -190.0, -589.2)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "oil_out": ((-895.1, 43.1, -7.0), (-955.1, 121.3, 57.6), (-930.1, 246.3, 120.0), (-894.3, 324.6, 15.0), (-834.6, 325.5, -209.3), (-560.0, 251.0, -308.0), (-148.2, 184.0, -228.4)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "oil_in": ((-819.1, 115.1, 100.3), (-866.6, 170.1, 96.9), (-905.0, 338.8, 99.9), (-850.4, 346.4, -40.6), (-727.9, 296.6, -229.0), (-157.6, 368.0, -228.4)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "fuel_supply": ((-851.9, -212.7, -184.5), (-972.6, -280.0, -395.0)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "fuel_inlet": ((-740.7, -157.4, -449.0), (-870.6, 4.6, -224.8)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "fuel_outlet": ((-818.9, -278.9, -397.3), (-821.5, -240.0, -334.0), (-811.4, -75.3, -74.6), (-895.4, 105.9, 8.4), (-830.3, 116.7, -81.8)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "fuel_tube": ((-780.7, 125.7, -167.2), (-676.6, 102.3, -285.5), (-590.3, 96.3, -307.2), (-481.0, 89.1, -307.7)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "fuel_pressure": ((-577.2, 89.1, -357.8), (-605.0, -168.4, -301.0), (-635.3, -298.3, -217.4), (-900.2, -482.5, 65.5), (-980.4, -491.7, 100.0)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "primer_right": ((-697.2, -193.4, -194.3), (-702.7, -175.4, -203.8), (-757.5, -31.2, -271.7), (-762.0, -21.2, -275.0)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "primer_left": ((-703.4, 186.4, -183.0), (-713.6, 131.4, -195.5), (-762.0, 39.8, -275.0)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "oil_pressure": ((-814.9, -105.0, 145.4), (-960.3, -460.6, 102.0)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "manifold": ((-794.5, 361.1, 89.0), (-839.8, 244.6, 173.2), (-937.3, -428.7, 133.4), (-972.2, -465.2, 130.0)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "manifold_tube": ((-522.0, 397.6, 99.0),),  # xyz-ok: read from photo A3, in the plane just outside the side baffle, moved 15 forward for the camera's own error there
    "primer_feed": ((-762.0, 0.0, -330.8), (-850.7, -170.9, -139.6), (-907.8, -332.7, 47.0), (-1033.8, -434.6, 108.0)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
    "drain_2": ((-153.4, 373.9, -79.6), (-194.3, 372.1, -106.2), (-241.9, 338.4, -146.8), (-310.6, 273.1, -142.0), (-339.7, 253.9, -111.0)),  # xyz-ok: fitted path, scripts/fit_pa24_lines.py
}

_P23107 = "nine photographs of shroud 23107-00 off PA-24-250 24-3357 (private, Drive folder 1odskYMBG3siaP9hImaGVOa-7CG54WNOt), scaled by its lug holes, which take the pump's screws 44.3 mm apart"

PA24_PUMP_SHROUD: dict[str, Claim] = {
    "sheet_t": mm_claim("sheet_t", 1.3, REC, f"{_P23107}; photo 5: edge of the sheet"),
    "width": mm_claim("width", 90.0, REC, f"{_P23107}; photo 6: 88 across, plus 2 so that it passes the ports of the modelled pump"),
    "depth": mm_claim("depth", 85.0, REC, f"{_P23107}; photos 6 and 7: 81 to 85 from the lugs to the round back"),
    "crown_len": mm_claim("crown_len", 90.0, REC, f"{_P23107}; photos 1, 7 and 8: 83 to 92 along the back"),
    "skirt_len": mm_claim("skirt_len", 73.0, REC, f"{_P23107}; photo 7: length of the two sides"),
    "slope_start": mm_claim("slope_start", 28.0, REC, f"{_P23107}; photo 7: how far from the back the foot starts to slope up to the sides"),
    "hole_x": mm_claim("hole_x", 32.0, REC, f"{_P23107}; photo 6: middle of the round opening from the lugs; the pump's own axis is 31.8 there"),
    "hole_dia": mm_claim("hole_dia", 62.0, ILL, f"photo 6 of the same part measures 46 to 48. Drawn larger because the dome of the modelled pump LW-15472 is 60 wide at this height (finding F27)"),
    "mouth_w": mm_claim("mouth_w", 25.0, REC, f"{_P23107}; photo 3: gap between the two horns of the plate"),
    "lug_drop": mm_claim("lug_drop", 7.4, REC, f"{_P23107}; photos 5 and 7: 6 to 8 from the lug holes to the end plate, just clear of the washers"),
    "lug_hole": mm_claim("lug_hole", 10.1, DRV, "lets the pump's 3/8 in screws STD-1882 through"),
    "washer_od": mm_claim("washer_od", 14.6, REC, f"{_P23107}; photo 7: washers fixed to the lugs"),
    "flange_t": mm_claim("flange_t", 8.31, DRV, "accessories/lycoming_lw15472: thickness of the pump's flange, where the lugs lie"),
    "screw_shift": mm_claim("screw_shift", 1.43, DRV, "lug and washer, less the pump's own washer STD-33 that they replace"),
    "spigot_od": in_claim("spigot_od", 0.75, REC, f"{_P23107}; photos 6 and 8: 17 to 18 mm, taken as 3/4 in tube"),
    "spigot_reach": mm_claim("spigot_reach", 71.0, REC, f"{_P23107}; photo 6: open end from the middle"),
    "spigot_in": mm_claim("spigot_in", 18.0, REC, f"{_P23107}; photo 6: middle of the tube from the back"),
    "spigot_down": mm_claim("spigot_down", 36.0, REC, f"{_P23107}; photos 1 and 8: middle of the tube from the end plate"),
    "port_x": mm_claim("port_x", 32.0, REC, f"{_P23107}; photos 5 and 7: 31 and 33 from the lugs to the holes over the pump's two ports"),
    "port_shift": mm_claim("port_shift", 5.0, ILL, "each hole moved this far toward its port of the modelled pump, whose two ports stand 11 off the axis; within the reading error of 3 plus 2 (finding F27)"),
    "port_down": mm_claim("port_down", 48.5, REC, f"{_P23107}; photo 7: the same holes from the end plate"),
    "port_dia": mm_claim("port_dia", 36.0, REC, f"{_P23107}; photo 7: 35 to 36"),
    "window_from": mm_claim("window_from", -30.0, REC, f"{_P23107}; photos 3 and 8: window under the end plate, from beside the air inlet; the pump's vent spout looks out of it"),
    "window_to": mm_claim("window_to", 19.0, REC, f"{_P23107}; as window_from, other end"),
    "window_len": mm_claim("window_len", 22.0, REC, f"{_P23107}; photo 8: height of that window"),
    "tab_leg": mm_claim("tab_leg", 24.0, REC, f"{_P23107}; photo 2: riveted tab inside the back"),
    "tab_hole_x": mm_claim("tab_hole_x", 65.0, REC, f"{_P23107}; photos 2 and 4: its hole 18 to 19 from the back, on the circle of the pump's cover screws"),
}

_A1 = "photo A1 (N8266P 24-3519 from ahead), scaled by the 77 in propeller"
_A2BAND = "photo A2 (N8266P, right side), on the solved camera at the cowling's own width"
_A4NAME = "photo A4 (N8266P, right side), along the cowling by the door's three latches"
_A6NAME = "photo A6 (N8266P, right side), scaled between the nose seam and the firewall and by the band's height"

# The paint N8266P wears, in MEDIS's own colours. Heights are in the engine's frame at the nose seam (x = -60).
PA24_LIVERY: dict[str, Claim] = {
    "band_top": mm_claim("band_top", 13.0, REC, f"{_A2BAND}: outer edge of the upper pinstripe (12 to 14)"),
    "band_bottom": mm_claim("band_bottom", -112.0, REC, f"{_A2BAND}: outer edge of the lower pinstripe (-112 to -115)"),
    "pinstripe": mm_claim("pinstripe", 14.5, REC, f"{_A2BAND}: 14 to 16. The photo also shows a third line, along the middle of the band behind the name and on the nose bowl; left out, the owner asked for one dark stripe"),
    "band_drop_per_m": mm_claim("band_drop_per_m", 18.0, REC, f"{_A2BAND}: how much lower the whole band stands a metre further aft (16 to 20)"),
    "band_front": mm_claim("band_front", 27.0, REC, f"{_A2BAND}: here, behind the lip, the dark ends in a light edge (22 to 32)"),
    "name_front": mm_claim("name_front", -95.0, REC, f"{_A4NAME}: front end of \"Comanche 250\" along the engine's axis. The left side is not photographed from abeam and mirrors the right"),
    "name_back": mm_claim("name_back", -670.0, REC, f"{_A4NAME}: its rear end (-669 to -688)"),
    "name_word": mm_claim("name_word", 432.0, REC, f"{_A4NAME}: length of the word without the figures, three quarters of the whole"),
    "name_base": mm_claim("name_base", 49.0, REC, f"{_A6NAME}: the letters stand this far above the band's lower edge"),
    "name_capital": mm_claim("name_capital", 36.0, REC, f"{_A6NAME}: height of the C; a pixel is 6.6 there"),
    "name_figure": mm_claim("name_figure", 29.0, REC, f"{_A6NAME}: height of 250"),
    "name_stroke": mm_claim("name_stroke", 6.0, REC, f"{_A4NAME}, by the band's height beside it: width of the line in the word. The letters are our own"),
    "figure_stroke": mm_claim("figure_stroke", 7.0, REC, f"{_A4NAME}, in the same way: width of the line in 250 (6.5 to 8)"),
    "spiral_start": mm_claim("spiral_start", 3.0, REC, f"{_A1}: radius where the light stripe begins, seen from ahead"),
    "spiral_pitch": mm_claim("spiral_pitch", 63.5, REC, f"{_A1}: growth of that radius in one turn, clockwise seen from ahead; 56 edges, 8 mm off on average"),
    "spiral_width": mm_claim("spiral_width", 30.0, REC, f"{_A1}: width of the light stripe seen from ahead"),
    "spiral_from_deg": Claim("spiral_from_deg", 210.0, "deg", REC, f"{_A1}: where it begins, from the aircraft's left (the photo's right) towards the top; on the real one this turns with the propeller"),
    "tip_band": mm_claim("tip_band", 51.0, REC, f"{_A1}: white tip, then bare metal, then a second white band, 51 to 52 each, taken as 2 in"),
    "paint_depth": mm_claim("paint_depth", 1.2, ILL, "real paint is under 0.1 thick. Here it is the outer 1.2 of the sheet itself, so nothing gets thicker and no colour shows through another"),
    "name_depth": mm_claim("name_depth", 0.8, ILL, "the letters lie in the band, which stays one piece under them"),
}

for _group, _claims in (("air_hoses", PA24_AIR_HOSES), ("ignition_leads", PA24_IGNITION_LEADS), ("lines", PA24_LINES), ("pump_shroud", PA24_PUMP_SHROUD), ("livery", PA24_LIVERY)):
    ALL_CLAIMS.update({f"{_group}.{_k}": _v for _k, _v in _claims.items()})
