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
    "control_seal_y": mm_claim(
        "control_seal_y",
        -111.0,
        REC,
        f"{_OPENINGS}: two-screw oval seal plate for the engine control cables, seen on the 1959 firewall only",
    ),
    "control_seal_z": mm_claim(
        "control_seal_z",
        -81.0,
        REC,
        f"{_OPENINGS}: two-screw oval seal plate for the engine control cables, height",
    ),
    "control_seal_len": mm_claim(
        "control_seal_len",
        64.0,
        REC,
        f"{_OPENINGS}: oval seal plate length; 70 mm over the plate in photo 7",
    ),
    "control_seal_w": mm_claim(
        "control_seal_w",
        48.0,
        REC,
        f"{_OPENINGS}: oval seal plate width; 50 mm in photo 7",
    ),
    "control_seal_bore": mm_claim(
        "control_seal_bore",
        33.0,
        REC,
        f"{_OPENINGS}: oval seal plate opening; 35 mm in photo 7",
    ),
    "grommet_y": mm_claim(
        "grommet_y",
        103.0,
        REC,
        f"{_OPENINGS}: left round grommet, read from the edge of the upright angle beside it; seen on the 1959 firewall only",
    ),
    "grommet_z": mm_claim(
        "grommet_z",
        -36.0,
        REC,
        f"{_OPENINGS}: left round grommet, height",
    ),
    "grommet_od": mm_claim(
        "grommet_od",
        50.0,
        REC,
        f"{_OPENINGS}: left round grommet; red rubber 43 mm across in photo 9",
    ),
    "grommet_bore": mm_claim(
        "grommet_bore",
        20.0,
        REC,
        f"{_OPENINGS}: left round grommet hole in photo 9",
    ),
    "wiring_y": mm_claim(
        "wiring_y",
        424.0,
        REC,
        f"{_OPENINGS}: left wiring hole in the crown, with the harness hanging from it in photo 9",
    ),
    "wiring_z": mm_claim(
        "wiring_z",
        119.0,
        REC,
        f"{_OPENINGS}: left wiring hole in the crown, height",
    ),
    "wiring_dia": mm_claim(
        "wiring_dia",
        36.0,
        REC,
        f"{_OPENINGS}: left wiring hole; 35 mm in photo 9",
    ),
    "crown_fitting_1_y": mm_claim(
        "crown_fitting_1_y",
        -437.0,
        REC,
        f"{_OPENINGS}: hose fitting through the right crown; {_N8266P} A2 has orange hoses on fittings in the same corner",
    ),
    "crown_fitting_1_z": mm_claim(
        "crown_fitting_1_z",
        123.5,
        REC,
        f"{_OPENINGS}: hose fitting through the right crown, height",
    ),
    "crown_fitting_2_y": mm_claim(
        "crown_fitting_2_y",
        -347.0,
        REC,
        f"{_OPENINGS}: hose fitting through the right crown; {_N8266P} A2 has orange hoses on fittings in the same corner",
    ),
    "crown_fitting_2_z": mm_claim(
        "crown_fitting_2_z",
        124.0,
        REC,
        f"{_OPENINGS}: hose fitting through the right crown, height",
    ),
    "crown_fitting_3_y": mm_claim(
        "crown_fitting_3_y",
        -311.0,
        REC,
        f"{_OPENINGS}: hose fitting through the right crown; {_N8266P} A2 has orange hoses on fittings in the same corner",
    ),
    "crown_fitting_3_z": mm_claim(
        "crown_fitting_3_z",
        162.0,
        REC,
        f"{_OPENINGS}: hose fitting through the right crown, height",
    ),
    "crown_fitting_5_y": mm_claim(
        "crown_fitting_5_y",
        -309.0,
        REC,
        f"{_OPENINGS}: hose fitting through the right crown; {_N8266P} A2 has orange hoses on fittings in the same corner",
    ),
    "crown_fitting_5_z": mm_claim(
        "crown_fitting_5_z",
        112.0,
        REC,
        f"{_OPENINGS}: hose fitting through the right crown, height",
    ),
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
        345.0,
        REC,
        "sized to fit inside the measured spinner rim (range 335 to 350 mm)",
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
        290.0,
        REC,
        "bare top cowls of N8107P (photos 20 to 22) and of the eBay listing in the loose part photos (pp. 2 and 3), cameras fitted to the panel itself: the two hinge lines run almost parallel. Photos 14, 16 and 17 agree, 13 does not (range 265 to 330 mm)",
    ),
    "hinge_y_fwd": mm_claim(
        "hinge_y_fwd",
        297.0,
        REC,
        "photo measurement of N8333P and N8052P, photos 13 to 17: hinge line at the seam (range 282 to 326 mm)",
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
}

PA24_COWL_CURVES: dict[str, tuple[tuple[float, ...], ...]] = {
    # Half sections (y, z) from the top centre to the bottom centre, airframe-local mm; mirrored for starboard.
    "firewall": ((0, 244), (150, 239), (289, 226), (355, 212), (399, 192), (454, 146), (493, 92), (517, 20), (526, -60), (524, -150),
                 (518, -260), (509, -350), (499, -439), (484, -505), (420, -560), (330, -600), (200, -624), (0, -632)),
    "middle": ((0, 228), (140, 221), (270, 200), (376, 165), (436, 120), (480, 55), (505, -25), (512, -110), (505, -210),
                 (490, -300), (470, -375), (438, -450), (380, -515), (300, -560), (180, -589), (0, -599)),
    "seam": ((0, 207), (150, 196), (297, 153), (361, 119), (413, 76), (448, 34), (464, -20), (467, -75), (461, -125), (446, -175),
             (413, -230), (367, -276), (290, -330), (190, -370), (0, -395)),
    # Inner edge of the cooling opening, about its own centre: an arch over the spinner between two low eyes.
    "opening": ((0, 178), (46.1, 171.9), (89, 154.2), (125.9, 125.9), (149.3, 96.9), (162.6, 72.4), (173.3, 54), (200, 48), (240, 47), (285, 44),
               (325, 34), (353, 12), (373, -19), (381, -52), (378, -82), (366, -117), (340, -148), (303, -173), (258, -191), (199, -204),
               (130, -212), (0, -218)),
    # Front crest of the rolled lip, about the opening's centre: an edge that follows the spinner, about 42 mm outside the opening elsewhere.
    "crest": ((0, 184.5), (57, 175.5), (103.2, 153), (132.7, 128.2), (152, 106.5), (165, 94.5), (183, 87.5), (208, 86), (248, 87.5), (297, 83.5),
             (345, 67), (385, 36), (411, -4), (424, -50), (421, -92), (406, -136), (376, -177), (332, -208), (277, -231), (210, -246), (120, -255),
             (0, -259)),
    # Height of the skin over the centreline (x, z).
    "crown": ((0, 244), (250, 243), (453, 240), (704, 231), (886, 221), (972, 214), (1020, 208)),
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
}
