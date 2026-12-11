"""Reopen the O-320-D2J accessory exports and check installed oil-door service."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import build123d as bd

from engines.lycoming_o320_d2j.subassemblies import accessories_and_plumbing as A
from engines.lycoming_o320_d2j.subassemblies import accessory_housing, crankcase, oil_filler, oil_sump_lw10828
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_baffles import build_c172p_baffles
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_cowling import build_c172p_cowling
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_plumbing import _build_oil_cooler_hoses
from powerplants.geometry import styled
from scripts.cad_component_exports import export_component, interferences
from scripts.check_memo import run_memo

LIMIT = 1.0  # mm³, service study comparison tolerance


def build_filler_scene(case, out):
    parts = oil_filler.build_oil_filler_and_dipstick()
    housing = accessory_housing.accessory_housing_components()[0]
    sump = oil_sump_lw10828.sump_casting()
    fixed = [case, housing, sump]
    envelopes = [styled(p, f"{name}_withdrawal_envelope", "#ec8b22")
                 for name, p in oil_filler.withdrawal_envelopes().items()]
    seated = interferences((p, obstacle) for p in parts for obstacle in fixed)
    swept = interferences((p, obstacle) for p in envelopes for obstacle in fixed)
    seat_gap = case.distance_to(parts[1])
    gasket_face = min(parts[1].faces().filter_by(bd.GeomType.PLANE),
                      key=lambda face: (face.center() - oil_filler.SEAT).dot(oil_filler.AXIS))
    contact = gasket_face.intersect(case)
    seat_support = sum(face.area for face in contact.faces()) if contact else 0.0
    export_component(bd.Compound(children=[case, *parts]), out, "d2j", "filler")
    return parts, envelopes, {"seated": seated, "withdrawal": swept, "gasket_case_gap_mm": seat_gap,
                              "gasket_case_support_pct": 100.0 * seat_support / gasket_face.area}


def build_installed_scene(case, parts, envelopes, out):
    baffles = build_c172p_baffles(include_oil_cooler=True).children
    closed = build_c172p_cowling(door_open_deg=0.0, include_firewall=False).children
    opened = build_c172p_cowling(door_open_deg=90.0, include_firewall=False).children
    hoses = _build_oil_cooler_hoses()
    door = next(p for p in closed if p.label == "0552173-27_Oil_Access_Door_Assembly")
    ray = bd.Edge.make_line(oil_filler.SEAT, oil_filler.SEAT + oil_filler.AXIS * 750.0)
    crossing = door.intersect(ray)
    door_exit = max(((vertex.center() - oil_filler.SEAT).dot(oil_filler.AXIS)
                     for vertex in crossing.vertices()), default=None) if crossing else None
    withdrawn_tip = (oil_filler.WITHDRAWN_TIP - oil_filler.SEAT).dot(oil_filler.AXIS)
    seated = interferences((p, obstacle) for p in parts for obstacle in [*baffles, *closed, *hoses])
    swept = interferences((p, obstacle) for p in envelopes for obstacle in [*baffles, *opened, *hoses])
    upper = next(p for p in opened if p.label == "0552162-24_Upper_Cowl_Assembly")
    opened_door = next(p for p in opened if p.label == door.label)
    doubler = next(p for p in opened if p.label == "1552004-32_Oil_Door_Internal_Doubler")
    rear = [p for p in baffles if p.label.startswith((
        "0555309-1_Baffle_Rear", "8406R_", "MS20822-8_8406R", "AN3-40A_8406R",
    ))]
    export_component(bd.Compound(children=[case, *parts, *envelopes, *rear, *hoses, upper, opened_door, doubler]),
                     out, "c172p", "filler_service")
    return {"seated": seated, "withdrawal": swept, "crosses_closed_door": door_exit is not None,
            "final_probe_tip_past_door_mm": withdrawn_tip - door_exit if door_exit is not None else None}


def build_alternator_scene(case, out):
    parts = A.build_bracketed_alternator()
    known = {p.label: p for p in parts}
    def part(suffix):
        return known[f"C172P_alternator_{suffix}"]

    driven = [known[f"C172P_28V_alternator_{name}"] for name in
              ("external_cooling_fan", "v_belt_pulley_study")]
    mounts = [p for p in parts if p.label.startswith("C172P_alternator_") and p != part("belt")]
    frames = [known[f"C172P_28V_alternator_{name}"] for name in
              ("drive_end_casting", "rear_end_casting")]
    pairs = [(p, fixed) for p in mounts for fixed in (case, *frames, part("belt"))]
    clear = interferences(pairs)
    clear["rotating"] = [
        interferences((p, rotor.rotate(bd.Axis((0, -137.0, -130.0), (1, 0, 0)), deg))
                      for p in mounts for rotor in driven)
        for deg in range(0, 360, 15)
    ]
    clear["seating_gap_mm"] = {
        "forward shoe to case": case.distance_to(part("forward_bracket")),
        "aft shoe to case": case.distance_to(part("aft_bracket")),
        "forward eye to frame": frames[0].distance_to(part("forward_bracket")),
        "aft eye to frame": frames[1].distance_to(part("aft_bracket")),
        "link to boss": case.distance_to(part("adjusting_link")),
        "link to spacer": part("adjusting_link").distance_to(part("adjusting_spacer")),
        "spacer to frame": frames[0].distance_to(part("adjusting_spacer")),
    }
    visible = [*mounts, *frames, *driven, part("belt"), known["C172P_28V_alternator_stator_band"]]
    export_component(bd.Compound(children=[case, *visible]), out, "d2j", "alternator")
    return clear


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--installed", action="store_true", help="also build the current cowl and baffles")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    target = args.out / "accessory-fit.json"
    with run_memo():
        case = crankcase.build_crankcase_half(-1)
        parts, envelopes, filler = build_filler_scene(case, args.out)
        report = {"overlap_tolerance_mm3": LIMIT, "standalone_filler": filler}
        target.write_text(json.dumps(report, indent=2) + "\n")
        print("Standalone filler:", filler, flush=True)
        alternator = build_alternator_scene(case, args.out)
        report["alternator"] = alternator
        target.write_text(json.dumps(report, indent=2) + "\n")
        print("Alternator:", alternator, flush=True)
        if args.installed:
            installed = build_installed_scene(case, parts, envelopes, args.out)
            report["installed_filler"] = installed
            target.write_text(json.dumps(report, indent=2) + "\n")
            print("Installed filler:", installed, flush=True)
    groups = [filler["seated"], filler["withdrawal"], alternator, *alternator["rotating"]]
    if args.installed:
        groups.extend([installed["seated"], installed["withdrawal"]])
    return int(any(hit[2] > LIMIT for group in groups for hit in group["overlaps_mm3"])
               or (args.installed and (not installed["crosses_closed_door"]
                   or installed["final_probe_tip_past_door_mm"] <= 0))
               or filler["gasket_case_gap_mm"] > 0.1
               or filler["gasket_case_support_pct"] < 99.0
               or max(alternator["seating_gap_mm"].values()) > 0.1)


if __name__ == "__main__":
    raise SystemExit(main())
