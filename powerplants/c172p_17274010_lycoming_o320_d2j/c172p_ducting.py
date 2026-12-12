"""Cessna 172P (serial 17274010) Induction, Cabin-Heat SCAT & Accessory Cooling Ducting.

Models the P696-12 Fig. 68C / Fig. 74 / D2065-3-13 Fig. 14-1 air ducting and starboard firewall
warm-air valve box forward of the firewall:
  - `S2282-2` cold ram-air transition hose (`2 x S1891-48` clamps) from `0552163-14` lower-cowl
    filter adapter pan to `0552164-4` carb airbox cold collar at `main`'s `MA-4SPA` inlet datum
  - `S1053K20T` (2.50 in ID) carburetor heat SCAT duct (`2 x S1891-48` clamps) from `0554006-1`
    No. 3 riser shroud pickup collar to `0552164-4` airbox starboard hot collar
  - `0753011-1` starboard firewall cabin-heat warm-air valve box (`1253032-1` hood, `0753010-1`
    flange seat, `1253037-1` control arm — Fig. 74 Code E, D2065-3-13 Fig. 14-1 Detail A for
    `17267585 thru 17275034`) seated on the starboard `1253031-3` firewall heater adapter
  - `S1053K20T18.50` (2.50 in ID, 18.5 in spec) cabin-heat fresh-air SCAT duct from `0555309-1`
    RH rear baffle takeoff collar to `0554001-9` muffler heater shroud fresh-air inlet
  - `S1053K24T27.00` (3.00 in ID, 27.0 in spec) cabin-heat hot-air SCAT duct from `0554001-9`
    muffler shroud outlet aft/up to `0753011-1` starboard firewall warm-air valve box
  - Illustrative `0.75 in` OD cooling blast tubes feeding rear baffle plenum air toward the dual
    `Slick 4251` magnetos and `ALX-8403` alternator rear cooling vents

Research: `research/10_c172p_plumbing_ducting_exhaust.md` (issue #54).
Coordinates: millimetres, +X forward, +Y port (left), +Z up.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from engines.lycoming_o320_d2j import engine as d2j_eng
from engines.lycoming_o320_d2j import interfaces as D2J_I
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_induction_datums as IND
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_exhaust import (
    _filleted_wire,
    muffler_shroud_ports,
    riser_3_shroud_pose,
    tube_sweep,
)
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_cabin_heat_routes as ROUTES
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_exhaust_routes as EXR
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_firewall import FIREWALL_FWD_X
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_DUCTING as DU
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_FIREWALL as FW
from powerplants.geometry import round_tube, single_solid, styled

SYSTEM_TAG = "ducting"
EXPLODE_VECTOR = (0.0, -140.0, -120.0)

SCAT_ORANGE = "#a84a2c"         # Wire-reinforced silicone-fiberglass SCAT / SCEET orange-red
COLD_HOSE_BLACK = "#2f353b"     # S2282-2 black neoprene-coated flexible ram-air hose
BLAST_TUBE_BLACK = "#383e45"    # 0.75 in SCAT/flexible cooling blast tube
VALVE_BOX_METAL = "#b6bec7"     # 0753011-1 / 1253032-1 stainless/alclad warm-air valve box
CLAMP_STEEL = Palette.MACHINED_STEEL
CADMIUM_GOLD = Palette.FASTENER_CADMIUM


def _clamp_band(name: str, origin: bd.Vector, axis: bd.Vector, od: float) -> bd.Solid:
    """S1891-48 worm-gear hose clamp band around a straight duct end (+0.6 mm radial clearance)."""
    u = axis.normalized()
    band = round_tube(origin + u * 4.0, origin + u * 13.0, od + 3.0, 0.9)
    return styled(single_solid(band, name), name, CLAMP_STEEL)


def _valve_box_geometry() -> dict[str, float]:
    x_fw = FIREWALL_FWD_X
    return {
        "x_base": x_fw + 28.6,  # seat flange against the 1253031-3 adapter (X_max = x_fw + 28.0)
        "y_box": -215.0,  # aligned with 1253031-3_Heater_Hose_Adapter_1 in c172p_firewall.py
        "z_box": FW["heater_duct_z"].value,
        "w": DU["valve_box_w"].value,
        "h": DU["valve_box_h"].value,
        "depth": DU["valve_box_depth"].value,
    }


def _valve_box_inlet_datum() -> tuple[bd.Vector, bd.Vector]:
    """Return (spigot_tip, outward_axis) of the 0753011-1 valve body's hose collar.

    D2065-3-13 Fig. 14-1 Detail A (17267585 thru 17275034): the valve body is a hood whose rectangular
    opening mates to the seat on the firewall, and the round hose collar is on its end face, axis
    parallel to the firewall. Here the collar is on the inboard end face, toward the duct's approach.
    """
    g = _valve_box_geometry()
    x_c = g["x_base"] + 4.0 + 0.5 * _hood_depth(g)
    if VALVE_COLLAR_FACE == "inboard":
        face = bd.Vector(x_c, g["y_box"] + 0.5 * (g["w"] - 10.0), g["z_box"])
        axis = bd.Vector(0.0, 1.0, 0.0)
    elif VALVE_COLLAR_FACE == "down":  # bottom end face
        face = bd.Vector(x_c, g["y_box"], g["z_box"] - 0.5 * _hood_height(g))
        axis = bd.Vector(0.0, 0.0, -1.0)
    elif VALVE_COLLAR_FACE == "outboard":
        face = bd.Vector(x_c, g["y_box"] - 0.5 * (g["w"] - 10.0), g["z_box"])
        axis = bd.Vector(0.0, -1.0, 0.0)
    else:  # "inboard_down" / "outboard_down": a lower corner, 45 deg, still parallel to the firewall
        axis = bd.Vector(0.0, 1.0 if VALVE_COLLAR_FACE == "inboard_down" else -1.0, -1.0).normalized()
        half = min(0.5 * (g["w"] - 10.0), 0.5 * _hood_height(g))
        face = bd.Vector(x_c, g["y_box"], g["z_box"]) + axis * (half * math.sqrt(2.0) * 0.85)
    return face + axis * VALVE_COLLAR_REACH, axis


def _hood_depth(g: dict[str, float]) -> float:
    """Hood projection from the seat flange (X): `valve_box_depth - 4`, or deeper when the collar is on the
    bottom face, so the hood stands 4 mm proud of the collar fore and aft."""
    spigot_od = DU["cabin_hot_duct_id"].value - DU["scat_slip_clearance"].value
    base = g["depth"] - 4.0
    return max(base, spigot_od + 8.0) if VALVE_COLLAR_FACE in ("down", "inboard_down", "outboard_down") else base


def _hood_height(g: dict[str, float]) -> float:
    # At least 4 mm proud of the collar on each side: at h - 10 = 76 mm the hood was within 0.2 mm of
    # the 75.6 mm collar and OCCT dropped the collar from the fuse.
    spigot_od = DU["cabin_hot_duct_id"].value - DU["scat_slip_clearance"].value
    return max(g["h"] - 10.0, spigot_od + 8.0)


# Collar tip distance beyond the hood face (mm, illustrative) and which end face carries the collar.
# Both faces keep the collar axis parallel to the firewall (Fig. 14-1 Detail A).
VALVE_COLLAR_REACH = 40.0
VALVE_COLLAR_FACE = ROUTES.VALVE_COLLAR_FACE


@memo
def _build_cabin_heat_valve_box() -> list[bd.Solid]:
    """Build 0753011-1 starboard firewall warm-air valve box (P696-12 Fig. 74 Detail A, D2065-3-13 Fig. 14-1)."""
    g = _valve_box_geometry()
    x_base, y_box, z_box, w, h, depth = g["x_base"], g["y_box"], g["z_box"], g["w"], g["h"], g["depth"]
    hot_id = DU["cabin_hot_duct_id"].value  # 76.2 mm (3.00 in)

    # Seat flange (0753010-1) and hood (1253032-1) projecting `valve_box_depth` from the firewall, deep
    # enough to carry the 3 in collar on its end face (#67 review follow-up; it was 36 mm deep).
    flange = bd.Pos(x_base + 2.0, y_box, z_box) * bd.Box(4.0, w, h)
    tip, axis = _valve_box_inlet_datum()
    spigot_od = hot_id - DU["scat_slip_clearance"].value
    hood_h = _hood_height(g)
    hood_d = _hood_depth(g)
    hood = bd.Pos(x_base + 4.0 + 0.5 * hood_d, y_box, z_box) * bd.Box(hood_d, w - 10.0, hood_h)
    centre = bd.Vector(tip.X, y_box, z_box)
    collar = C.cyl_along(centre, tip, spigot_od)
    collar_bore = C.cyl_along(tip - axis * (VALVE_COLLAR_REACH + 12.0), tip + axis * 2.0, spigot_od - 2.0 * DU["spigot_wall"].value)
    back_bore = C.cyl_x(x_base - 2.0, x_base + 24.0, 44.0, y_box, z_box)

    box_raw = C.fuse_all([flange, hood, collar]).cut(back_bore, collar_bore)
    box = single_solid(box_raw, "0753011-1_Firewall_Cabin_Heat_Valve_Box")

    # External control arm (1253037-1) on the end face away from the hose collar.
    arm_side = 1.0 if VALVE_COLLAR_FACE.startswith("outboard") else -1.0
    arm = bd.Pos(x_base + 22.0, y_box + arm_side * ((w - 10.0) / 2.0 + 5.0), z_box + 8.0) * bd.Box(8.0, 10.0, 34.0)
    arm_s = single_solid(arm, "1253037-1_Cabin_Heat_Valve_Arm")

    return [
        styled(box, "0753011-1_Firewall_Cabin_Heat_Valve_Box", VALVE_BOX_METAL),
        styled(arm_s, "1253037-1_Cabin_Heat_Valve_Arm", CADMIUM_GOLD),
    ]


def bent_duct_points(a_tip: bd.Vector, a_dir: bd.Vector, b_tip: bd.Vector, b_dir: bd.Vector, corners, *, lead: float,
                     a_over: float = 0.0, b_over: float = 0.0) -> list[bd.Vector]:
    """Polyline of a routed duct: `a_over` / `b_over` mm slid over each spigot, `lead` mm straight beyond each tip,
    and the router's free corners between (the same points `scripts/study_c172p_muffler_position.py` optimises)."""
    a_dir, b_dir = a_dir.normalized(), b_dir.normalized()
    return [a_tip - a_dir * a_over, a_tip + a_dir * lead, *(bd.Vector(*c) for c in corners), b_tip + b_dir * lead, b_tip - b_dir * b_over]


def _bent_duct(name: str, pts: list[bd.Vector], bend_r: float, od: float, wall: float, color: str) -> bd.Solid:
    """Duct swept along straight runs and `bend_r` arcs (refusing a bend tighter than the duct)."""
    return tube_sweep(name, _filleted_wire(pts, bend_r=bend_r), od, wall, color)


def fresh_takeoff_datum() -> tuple[bd.Vector, bd.Vector]:
    """(spigot tip, outward axis) of the cabin fresh-air takeoff collar on the aft face of a rear baffle."""
    face, axis, _bore = H.fresh_takeoff_face()
    p = math.degrees(math.atan2(math.hypot(axis.Y, axis.Z), -axis.X))
    return face + axis * fresh_collar_len(p), axis


# Fresh-air takeoff collar projection aft of the baffle (mm, illustrative), for a collar square to the baffle.
FRESH_COLLAR_LEN = 34.0


def fresh_collar_len(pitch_deg: float = 0.0) -> float:
    """Collar length along its axis: long enough that the SCAT end sliding `scat_insertion` mm over it clears the
    baffle face by 4 mm when the collar is pitched (its upper rim leans toward the face by R tan(pitch))."""
    if pitch_deg <= 0.0:
        return FRESH_COLLAR_LEN
    a = math.radians(pitch_deg)
    r_scat = 0.5 * DU["cabin_fresh_duct_id"].value + DU["scat_wall"].value + 0.5
    return max(FRESH_COLLAR_LEN, DU["scat_insertion"].value + r_scat * math.tan(a) + 4.0 / math.cos(a))


@memo
def _build_induction_and_cabin_ducts() -> list[bd.Solid]:
    """Build S2282-2 cold ram-air hose, S1053K20T carb-heat duct, and Fig. 74 cabin-heat SCAT ducts."""
    parts: list[bd.Solid] = []
    wall = DU["scat_wall"].value

    # 1. Cold Ram-Air Transition Hose (S2282-2, Fig. 68C-68) from filter pan to carb airbox cold collar
    filter_pose = H.filter_pose()
    f_loc, f_dir, f_dia = IND.filter_outlet()
    f_world = (filter_pose * bd.Location(tuple(f_loc))).position
    f_tip = (filter_pose * bd.Location(tuple(f_loc + f_dir))).position
    f_n = (f_tip - f_world).normalized()

    carb_pt, _ = d2j_eng.carb_inlet()
    airbox_pose = bd.Pos(*carb_pt)
    c_loc, c_dir, c_dia = IND.airbox_ports()["cold"]
    c_world = (airbox_pose * bd.Location(tuple(c_loc))).position
    c_n = bd.Vector(*c_dir).normalized()

    cold_od = DU["cold_hose_od"].value  # 79.0 mm
    p0_cold = f_world + f_n * 2.0
    p1_cold = c_world + c_n * 2.0
    # Slight starboard jog (Y=-28 mm) and gentle exit tangent clear 0555259-14/-10 LH front baffle
    # and 0555307-1 forward center adapter while entering the airbox collar axially.
    cold_edge = bd.Edge.make_spline(
        [p0_cold, bd.Vector(-155.0, -28.0, -380.0), p1_cold],
        tangents=[(-bd.Axis.X.direction + 0.25 * bd.Axis.Z.direction).normalized(), -c_n],
    )
    cold_wire = bd.Wire([cold_edge])
    cold_hose_raw = tube_sweep("S2282-2_Cold_Ram_Air_Hose", cold_wire, cold_od, wall, COLD_HOSE_BLACK)
    # Trim the start end square to the curved-chin filter adapter collar plane (0552163-14).
    cold_hose = single_solid(
        cold_hose_raw.split(bd.Plane(origin=p0_cold, z_dir=f_n), keep=bd.Keep.TOP),
        "S2282-2_Cold_Ram_Air_Hose",
    )
    parts.append(styled(cold_hose, "S2282-2_Cold_Ram_Air_Hose", COLD_HOSE_BLACK))
    clamp_a, clamp_b = 12.0 / cold_edge.length, 21.0 / cold_edge.length
    parts.append(tube_sweep("S1891-48_Cold_Hose_Clamp_Filter", bd.Wire([cold_edge.trim(clamp_a, clamp_b)]), cold_od + 2.4, 0.8, Palette.MACHINED_STEEL))
    parts.append(_clamp_band("S1891-48_Cold_Hose_Clamp_Airbox", p1_cold, c_n, cold_od))

    # 2. Carburetor Heat Flexible Duct (S1053K20T, Fig. 68C-52) from 0554006-1 No. 3 shroud to airbox hot collar
    _, s_world, s_dir = riser_3_shroud_pose()
    h_loc, h_dir, h_dia = IND.airbox_ports()["heat"]
    h_world = (airbox_pose * bd.Location(tuple(h_loc))).position
    h_n = bd.Vector(*h_dir).normalized()

    ch_od = DU["carb_heat_duct_id"].value + 2.0 * wall  # 67.5 mm
    p0_ch = s_world + s_dir * 2.0
    p1_ch = h_world + h_n * 2.0
    # Routed with the passage router from the jacket pickup on riser 3 to the airbox hot collar (#71 study).
    ch_pts = bent_duct_points(p0_ch, s_dir, p1_ch, h_n, EXR.CARB_HEAT_SCAT_CORNERS, lead=EXR.CARB_HEAT_LEAD)
    parts.append(_bent_duct("S1053K20T_Carb_Heat_SCAT_Duct", ch_pts, EXR.CARB_HEAT_BEND_R, ch_od, wall, SCAT_ORANGE))
    parts.append(_clamp_band("S1891-48_Carb_Heat_Clamp_Shroud", p0_ch, s_dir, ch_od))
    parts.append(_clamp_band("S1891-48_Carb_Heat_Clamp_Airbox", p1_ch, h_n, ch_od))

    # 3. Cabin Heat Fresh-Air SCAT Duct (S1053K20T18.50, Fig. 74-19 Code B)
    #    From the rear-baffle takeoff collar (ROUTES.FRESH_TAKEOFF) -> 0554001-9 shroud fresh inlet
    shroud_ports = muffler_shroud_ports()
    fr_world, fr_dir, fr_id = shroud_ports["fresh_inlet"]
    fr_od = fr_id + 2.0 * wall  # 67.5 mm

    # Takeoff collar on the aft face of a rear baffle (ROUTES.FRESH_TAKEOFF), the duct routed from it to the
    # shroud inlet with the passage router (#71 study), sliding `insertion` mm over both spigots.
    spigot_wall = DU["spigot_wall"].value
    insertion = DU["scat_insertion"].value
    bf_tip, bf_dir = fresh_takeoff_datum()
    # A pitched collar meets the baffle face in an ellipse: run it past the face, then trim it 0.5 mm aft of the sheet.
    collar_id = fr_id - DU["scat_slip_clearance"].value
    pitch_tan = math.hypot(bf_dir.Y, bf_dir.Z) / max(abs(bf_dir.X), 1e-6)
    collar_len = fresh_collar_len(math.degrees(math.atan(pitch_tan)))
    overrun = (collar_id / 2.0) * pitch_tan + 1.0
    baf_collar = round_tube(bf_tip, bf_tip - bf_dir * (collar_len + overrun), collar_id, spigot_wall)
    x_face = bf_tip.X - bf_dir.X * collar_len - 0.5
    trim = bd.Pos(x_face - 200.0, bf_tip.Y, bf_tip.Z) * bd.Box(400.0, 400.0, 400.0)
    baf_collar = single_solid(baf_collar.intersect(trim), "0555309 collar trimmed at the baffle face")
    # #72: riveted flange flat on the baffle's aft face (0.2 mm off it), around the collar's elliptical footprint,
    # bored on the collar axis so the collar opens through the cut in the sheet into the plenum (illustrative).
    face_pt, _axis, bore = H.fresh_takeoff_face()
    cos_p = max(abs(bf_dir.X), 1e-6)
    fl_t, fl_margin = 1.6, 8.0
    fl_plane = bd.Plane((face_pt.X - 0.2, face_pt.Y, face_pt.Z), x_dir=(0.0, 1.0, 0.0), z_dir=(-1.0, 0.0, 0.0))
    flange = bd.extrude(fl_plane * bd.Ellipse(collar_id / 2.0 + fl_margin, collar_id / (2.0 * cos_p) + fl_margin), amount=fl_t)
    bore_cut = C.cyl_along(face_pt + bf_dir * -20.0, face_pt + bf_dir * (collar_len + 5.0), bore)
    flange = single_solid(flange, "0555309 collar flange")
    baf_collar = single_solid(C.fuse_all([baf_collar, flange]).cut(bore_cut), "0555309_Cabin_Heat_Baffle_Collar")
    parts.append(styled(single_solid(baf_collar, "0555309_Cabin_Heat_Baffle_Collar"), "0555309_Cabin_Heat_Baffle_Collar", VALVE_BOX_METAL))
    fr_pts = bent_duct_points(bf_tip, bf_dir, fr_world, fr_dir, ROUTES.FRESH_AIR_SCAT_CORNERS, lead=ROUTES.SPIGOT_LEAD,
                              a_over=insertion, b_over=insertion)
    parts.append(_bent_duct("S1053K20T18_50_Cabin_Heat_Fresh_Air_SCAT", fr_pts, ROUTES.DUCT_BEND_R["fresh"], fr_od, wall, SCAT_ORANGE))
    # Clamp bands (4-13 mm along the axis from the point given) sit over the middle of each overlap.
    parts.append(_clamp_band("S1891-48_Cabin_Fresh_Clamp_Baffle", bf_tip - bf_dir * (insertion / 2.0 + 8.5), bf_dir, fr_od))
    parts.append(_clamp_band("S1891-48_Cabin_Fresh_Clamp_Shroud", fr_world - fr_dir * (insertion / 2.0 + 8.5), fr_dir, fr_od))

    # 4. Cabin Heat Hot-Air SCAT Duct (S1053K24T27.00, Fig. 74-13, 3.00 in ID)
    #    Routed corners (c172p_cabin_heat_routes.py), with straight legs sliding `insertion` mm over the shroud
    #    outlet and valve-body collar.
    hot_world, hot_dir, hot_id = shroud_ports["hot_outlet"]
    hot_od = hot_id + 2.0 * wall  # 80.2 mm
    vb_world, vb_dir = _valve_box_inlet_datum()
    hot_dir = hot_dir.normalized()
    insertion = DU["scat_insertion"].value
    hot_pts = bent_duct_points(hot_world, hot_dir, vb_world, vb_dir, ROUTES.HOT_AIR_SCAT_CORNERS, lead=ROUTES.SPIGOT_LEAD,
                               a_over=insertion, b_over=insertion)
    hot_duct = _bent_duct("S1053K24T27_00_Cabin_Heat_Hot_Air_SCAT", hot_pts, ROUTES.DUCT_BEND_R["hot"], hot_od, wall, SCAT_ORANGE)
    parts.append(hot_duct)
    parts.append(_clamp_band("S1891-48_Cabin_Hot_Clamp_Shroud", hot_world - hot_dir * (insertion / 2.0 + 8.5), hot_dir, hot_od))
    parts.append(_clamp_band("S1891-48_Cabin_Hot_Clamp_ValveBox", vb_world - vb_dir * (insertion / 2.0 + 8.5), vb_dir, hot_od))
    # Mid-span cushioned support clamp (MS21919DG48 / Fig. 68C-42) at the middle of the duct
    spine = _filleted_wire(hot_pts, bend_r=ROUTES.DUCT_BEND_R["hot"])
    mid_c, run = spine @ 0.5, (spine % 0.5).normalized()
    mid_clamp = round_tube(mid_c - run * 6.0, mid_c + run * 6.0, hot_od + 5.2, 1.8)
    parts.append(styled(single_solid(mid_clamp, "MS21919DG48_Cabin_Hot_Mid_Clamp"), "MS21919DG48_Cabin_Hot_Mid_Clamp", BLAST_TUBE_BLACK))

    return parts


@memo
def _build_cooling_blast_tubes() -> list[bd.Solid]:
    """Build illustrative 0.75 in accessory cooling blast tubes for dual Slick 4251 magnetos & ALX-8403."""
    od = DU["blast_tube_od"].value  # 19.05 mm
    wall = 1.6
    parts: list[bd.Solid] = []

    # Keep the baffle takeoffs fixed in the airframe. Carry the outlet and its
    # terminal bend with the housing register, preserving the aim and stand-off.
    for index, (side, sign, baffle_x) in enumerate((
        ("LH", +1, H.BAFFLE_LH_AFT_X),
        ("RH", -1, H.BAFFLE_RH_AFT_X),
    )):
        y, z, _ = D2J_I.MAGNETO_MOUNTS_YZC[index]
        _, original_z, _ = D2J_I.LEGACY_MAGNETO_MOUNTS_YZC[index]
        rise = z - original_z
        points = [
            bd.Vector(baffle_x - H.BAFFLE_SHEET_T - 1.5, sign * 82.0, 184.0),
            bd.Vector(-598.0, sign * 82.0, 184.0),
            bd.Vector(-618.0, y, 82.0 + rise),
            bd.Vector(-618.0, y, 46.0 + rise),
        ]
        parts.append(tube_sweep(
            f"C172P_{side}_Magneto_Blast_Tube",
            _filleted_wire(points, start_tan=bd.Vector(-1, 0, 0), end_tan=bd.Vector(0, 0, -1), bend_r=24.0),
            od,
            wall,
            BLAST_TUBE_BLACK,
        ))

    # 3. ALX-8403 Alternator cooling blast tube (from 0555250-9 RH front baffle below #1 head fins toward rear vents)
    x_rh_fwd = H.BAFFLE_RH_FWD_X - H.BAFFLE_SHEET_T
    alt_pts = [
        bd.Vector(x_rh_fwd - 1.5, -206.0, -114.0),
        bd.Vector(-165.0, -214.0, -116.0),
        bd.Vector(-212.0, -196.0, -122.0),
        bd.Vector(-226.0, -162.0, -124.0),
    ]
    parts.append(
        tube_sweep(
            "C172P_ALX8403_Alternator_Blast_Tube",
            _filleted_wire(alt_pts, start_tan=bd.Vector(-1.0, 0.0, 0.0), end_tan=bd.Vector(0.0, 1.0, 0.0), bend_r=22.0),
            od,
            wall,
            BLAST_TUBE_BLACK,
        )
    )

    return parts


def build_c172p_ducting() -> bd.Compound:
    """Build all Cessna 172P (17274010) induction, cabin-heat SCAT ducts, valve box, and blast tubes."""
    parts: list[bd.Solid] = [
        *_build_cabin_heat_valve_box(),
        *_build_induction_and_cabin_ducts(),
        *_build_cooling_blast_tubes(),
    ]
    return bd.Compound(label="Cessna_172P_17274010_Ducting_and_Cabin_Heat", children=parts)


@model
def c172p_ducting() -> bd.Compound:
    """Zero-argument `cad` entrypoint for Cessna 172P (17274010) ducting & cabin-heat valve box."""
    return build_c172p_ducting()


if __name__ == "__main__":
    c172p_ducting()
