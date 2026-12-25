#!/usr/bin/env python3
"""Audit an engine's ignition harness with the shared rules in `core/routing/audit.py` (issue #116).

One check for every engine: lead against lead (overlap and surface gap), lead against the engine, its accessories
and the installation around it (mount, isolators, firewall, baffles, hoses, ducts), exhaust clearance outside the
plug terminal zone, bend radius on the swept centreline, and continuity through every socket, clamp, grommet, clip
and terminal. Each engine below supplies its leads, stations, shared zones, parts, allowances and known failures.

    python scripts/check_harness_audit.py --engine o320-d2j  [--json OUT]
    python scripts/check_harness_audit.py --engine io320-b1a [--json OUT]

The engine and installation context is built through the geometry cache (`scripts/geometry_cache.py`), so a run
after a harness-only change rebuilds only the harness.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.routing.audit import (  # noqa: E402
    Allowance, KnownFailure, Lead, Limits, SharedZone, Station, audit, sample_wire, split_context,
)


def _measurements():
    """The measurements kept between runs and engines (`scripts/proofs.py`)."""
    from core.routing import measure, passage
    from scripts.geometry_cache import enabled
    from scripts.proofs import Proofs, code_of

    return Proofs("harness", code_of(measure, passage)) if enabled() else None


def _flatten(obj, fallback: str = "") -> list:
    import build123d as bd

    if isinstance(obj, bd.Solid):
        if not obj.label and fallback:
            obj.label = fallback
        return [obj]
    if isinstance(obj, (list, tuple)):
        return [s for item in obj for s in _flatten(item, fallback)]
    if getattr(obj, "children", None):
        return [s for child in obj.children for s in _flatten(child, child.label or obj.label or fallback)]
    out = []
    for s in obj.solids():
        s.label = obj.label or fallback
        out.append(s)
    return out


def _vec(v) -> tuple[float, float, float]:
    return (float(v[0]), float(v[1]), float(v[2])) if not hasattr(v, "X") else (float(v.X), float(v.Y), float(v.Z))


# --- O-320-D2J in the C172P (17274010) bay -------------------------------------------------------------------------

# The plug terminal zone, where a lead meets its hot cylinder head and no exhaust limit applies: within this distance
# of the plug terminal (`derived`: the 2026-12-09 router study's heat margin ramped from 30 mm out of the tip to its
# full 25 mm at 55 mm; `harness_routes.HOT_EXEMPT` is the same zone for scripts/route_d2j_harness.py).
D2J_HOT_EXEMPT = 55.0
D2J_EXHAUST = ("_Exhaust_Riser_", "1754001-25_Transverse_Muffler", "0554001-9_Muffler_Cabin_Heat_Shroud", "0554006-1_",
               "Exhaust_", "Tailpipe")

D2J_ALLOWANCES = (
    Allowance("Harness_lead_cyl_*_lower", "Harness_elbow_cyl_{n}_lower", -1.0,
              "a lower lead ends inside its own terminal elbow"),
    Allowance("Harness_lead_cyl_*", "Harness_bnut_cyl_{n}_{level}", -1.0, "a lead ends inside its own plug's B-nut"),
    Allowance("Harness_lead_cyl_*", "Cylinder_{n}__spark_plug_insert_{side}_*", -1.0,
              "a lead ends in the insert of its own plug"),
    Allowance("Harness_lead_cyl_*", "*REM38E_cyl_{n}_{level}_*", -1.0, "a lead ends on its own plug's terminal"),
    Allowance("Harness_lead_cyl_*", "Slick_437[01]_*_output_socket_*", 0.4,
              "a lead leaves its magneto outlet through the socket bore, 0.5 mm round the lead"),
    Allowance("Harness_lead_cyl_*", "Slick_4[32][75][01]_*_harness_plate", 0.4,
              "the harness plate's outlet holes clear each lead by 0.5 mm"),
    Allowance("Harness_lead_cyl_*", "Bendix_S4LN-2*_harness_cap", 0.4,
              "a Bendix harness cap's outlet bores (7.2 mm) clear each lead by about 0.45 mm"),
    Allowance("Harness_lead_cyl_*_upper", "Support_*_top_Harness_loop_clamp_cushion", 0.4,
              "top clip cushion bore is OD + 1 mm: 0.5 mm round the lead it holds"),
    Allowance("Harness_lead_cyl_*_lower", "Support_*_Harness_clamp_cushion", 0.1,
              "a lower clamp's cushion bore is OD + 0.4 mm: 0.2 mm round each lead it holds"),
    Allowance("Harness_lead_cyl_*_lower", "Support_*_clamp_stay", 0.4,
              "a lower clamp's stay starts on the cushion round the leads it holds"),
)

# Findings still open after the clamp-to-clamp routes (issue #116): none. The audit fails the moment one is fixed and
# still listed here, so the list only shrinks.
D2J_KNOWN: tuple[KnownFailure, ...] = ()


D2J_ID = "lycoming_o320_d2j"


def _d2j_leads(engine_id: str = D2J_ID):
    import build123d as bd

    from engines.lycoming_io320_b1a.assemblies.pa30_routes import _connector
    from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly
    from engines.lycoming_o320_d2j import harness_routes as HR, harness_stations as HS, interfaces as I, ports as P
    from engines.lycoming_o320_d2j.subassemblies import accessories_and_plumbing as A
    from powerplants.geometry import sweep

    from engines.lycoming_o320_d2j.assemblies.standalone_engine import magnetos

    # The engine's own magnetos: a plain-drive Slick sits forward without its pilot adapter, and a Bendix lead starts
    # at its harness cap socket (`accessories_and_plumbing.bendix_socket_shifts`).
    pair = magnetos(engine_id)
    plain, shifts = A.magneto_plain_sides(*pair), A.bendix_socket_shifts(*pair)
    leads = []
    for number, upper, wire in A.harness_lead_routes(plain, shifts):
        label = f"Harness_lead_cyl_{number}_{'upper' if upper else 'lower'}"
        socket = bd.Vector(*P.socket_center(number, upper))
        if (number, upper) in shifts:
            socket += bd.Vector(*shifts[number, upper])
        elif P.magneto_side(number, upper) in plain:
            socket += bd.Vector(P.ADAPTER_DEPTH, 0.0, 0.0)
        start = Station("magneto socket", _vec(socket), (-1.0, 0.0, 0.0))
        target, approach = _connector(I.CYLINDERS[number], cylinder_assembly.spark_connector(1 if upper else -1))
        tip = target + approach * 0.18
        if upper:
            end = Station("plug terminal", _vec(tip), _vec(-approach))
        else:
            corner = tip + approach * HR.ELBOW_DROP
            end = Station("lower terminal elbow", _vec(corner), _vec(-bd.Vector(*HR.elbow_axis(number))))
        # Every station between the socket and the plug (engines/lycoming_o320_d2j/harness_stations.py), in this
        # lead's slot and along the direction it runs.
        t = HS.tag(number, upper)
        via = [Station(st.name, _vec(bd.Vector(*st.slot(t))), st.tangent)
               for st in HS.lead_stations(number, upper)[1:-1]]
        leads.append(Lead(label, HR.LEAD_OD, sample_wire(wire, 1.0), start, end, tuple(via),
                          hot_exempt=(_vec(tip), D2J_HOT_EXEMPT),
                          solid=sweep(label, wire, HR.LEAD_OD, 0.0, "#202020")))
    return leads


def _d2j_context(engine_id: str = D2J_ID) -> dict[str, list]:
    """{group: [solids]} round the harness of the D2J, or of another O-320 built from its groups: the standalone
    engine (cached group by group as the full assembly check caches it, the leads left out) and the C172P
    installation parts that sit round the engine."""
    from families.lycoming_parallel_valve.variants import variant
    from scripts.check_memo import run_memo
    from scripts.stored_parts import engine_groups, engine_parts

    prefix = engine_id.removeprefix("lycoming_")
    groups: dict[str, list] = {}
    with run_memo():
        for name, build, build_args in variant(engine_id).standalone_groups(include_crankcase_hardware=False,
                                                                             crank_deg=30.0):
            if name in ("crankshaft", "starter_ring"):
                continue  # inside the case, or at the front of it: nowhere near a lead
            t = time.monotonic()
            parts = engine_parts(f"{prefix}_standalone__{name}", build, *build_args)
            if name == "harness":
                parts = [p for p in parts if not (p.label or "").startswith("Harness_lead_")]
            groups[f"engine:{name}"] = parts
            print(f"  engine group {name}: {len(parts)} parts in {time.monotonic() - t:.0f} s", flush=True)
    t = time.monotonic()
    groups.update(engine_groups("c172p_harness_audit_installation_v1", _d2j_installation))
    print(f"  installation: {sum(len(v) for k, v in groups.items() if k.startswith('c172p'))} parts in "
          f"{time.monotonic() - t:.0f} s", flush=True)
    return groups


def _d2j_installation() -> dict[str, list]:
    """The C172P parts round the engine: mount with its isolators, firewall, baffles and oil cooler, induction,
    cowling, and the Part 2 exhaust, ducting and plumbing."""
    from scripts.check_c172p_part2_plumbing_exhaust import _build_context, _flatten_labeled
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_engine_mount import build_c172p_engine_mount
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_ducting, c172p_exhaust, c172p_plumbing

    ctx = _build_context()
    return {
        "c172p:mount": _flatten_labeled(build_c172p_engine_mount(include_isolators=True)),
        "c172p:firewall": ctx["firewall"],
        "c172p:baffles": ctx["baffles"],
        "c172p:induction": ctx["induction"],
        "c172p:cowling": ctx["cowling"],
        "c172p:exhaust": _flatten_labeled(c172p_exhaust.build_c172p_exhaust()),
        "c172p:ducting": _flatten_labeled(c172p_ducting.build_c172p_ducting()),
        "c172p:plumbing": _flatten_labeled(c172p_plumbing.build_c172p_plumbing()),
    }


D2J_ZONE_R = 35.0  # leads converging on a clamp or grommet they share, within this of its centre, mm
D2J_ZONE_GAP = 0.5  # gap between two leads there, mm (in the hardware itself they sit 1.2 mm apart)


def _d2j_zones() -> list[SharedZone]:
    """Each station that holds several leads (grommets, crossover and rail clamps) is a zone where they converge."""
    from engines.lycoming_o320_d2j import harness_stations as HS

    zones = []
    for st in HS.harness_stations().values():
        if len(st.slots) > 1:
            members = frozenset(f"Harness_lead_cyl_{t[0]}_{'upper' if t[1] == 'U' else 'lower'}" for t in st.slots)
            zones.append(SharedZone(st.name, st.origin, D2J_ZONE_R, members, D2J_ZONE_GAP))
    return zones


def audit_d2j(limits: Limits, engine_id: str = D2J_ID):
    from engines.lycoming_o320_d2j import harness_routes as HR
    from families.lycoming_parallel_valve.variants import variant

    t = time.monotonic()
    leads = _d2j_leads(engine_id)
    print(f"Built {len(leads)} leads in {time.monotonic() - t:.0f} s", flush=True)
    groups = _d2j_context(engine_id)
    parts, hot = split_context(groups, D2J_EXHAUST)  # exhaust is a part too: see `split_context`
    print(f"Context: {len(parts)} parts, {len(hot)} of them exhaust", flush=True)
    stale = [str(d) for d in HR.stale_stations()]
    return audit(f"{variant(engine_id).model} (C172P 17274010)", leads, zones=_d2j_zones(), parts=parts, exhaust=hot,
                 allowances=D2J_ALLOWANCES,
                 known=D2J_KNOWN, limits=Limits(**{**limits.__dict__, "bend_r": HR.BEND_R}), stale=stale, remember=_measurements())


# --- IO-320-B1A in the PA-30 nacelle (powerplants/firewall_forward.py) ----------------------------------------------

IO320_HOT_EXEMPT = 55.0
IO320_EXHAUST = ("exhaust", "Exhaust", "stack", "Stack")
IO320_ALLOWANCES = (
    Allowance("Harness_lead_cyl_*_lower", "Harness_elbow_cyl_{n}_lower", -1.0,
              "a lower lead ends inside its own terminal elbow"),
    Allowance("Harness_lead_cyl_*", "REM38E_cyl_{n}_{level}*", -1.0, "a lead ends on its own plug's terminal"),
    Allowance("Harness_lead_cyl_*", "Support_*_Harness_loop_clamp_cushion", 0.1,
              "two leads sit 0.3 mm inside each loop clamp's cushion bore"),
    Allowance("Harness_lead_cyl_*", "Support_*_bracket_stay", 0.4, "the loop clamp's stay holds the cushion"),
)

_116 = "https://github.com/Gideonamani/medis/issues/116"

# Findings on main when the audit came in (2026-12-15, main 91b75b5): the PA-30 harness had no installation-wide
# check before this audit. Each is fixed by the #116 work that follows; the list may only shrink.
IO320_KNOWN: tuple[KnownFailure, ...] = (
    KnownFailure("bend", "Harness_lead_cyl_*", _116, "the smoothed splines bend tighter than BEND_R near their ends"),
    KnownFailure("exhaust", "Harness_lead_cyl_*_lower <-> 23850-0*_formed_stack", _116,
                 "the lower leads pass the formed stacks closer than 25 mm (2L 2.5 mm)"),
    KnownFailure("lead-part", "Harness_lead_cyl_*_upper <-> Cowl_upper_panel_*", _116,
                 "1U cuts the upper cowl panel"),
    KnownFailure("lead-part", "Harness_lead_cyl_*_upper <-> Install_baffle_*", _116,
                 "upper leads cross the cowl seals and run under 1 mm from the baffle side sheets"),
    KnownFailure("lead-part", "Harness_lead_cyl_*_lower <-> Support_*_lower_Harness_loop_clamp_cushion", _116,
                 "3L and 4L press 0.06 mm3 into the lower loop clamp cushions"),
)


def _io320_leads():
    import build123d as bd

    from engines.lycoming_io320_b1a import interfaces as I
    from engines.lycoming_io320_b1a.assemblies.installation_datums import PA30Fit
    from engines.lycoming_io320_b1a.assemblies.pa30_routes import _connector, ignition_endpoints
    from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly
    from powerplants import firewall_forward as FF
    from powerplants.geometry import sweep

    holds = {(bank, upper): centre for _, bank, upper, centre in FF.harness_clamp_holds()}
    routes, elbows = FF._harness(False, False)  # the same call `harness_routes` and `harness_plug_elbows` make
    arm = {number: level for number, _end, _corner, level in elbows}  # each lower elbow's horizontal arm direction
    leads, zones = [], []
    for number, upper, wire in routes:
        label = f"Harness_lead_cyl_{number}_{'upper' if upper else 'lower'}"
        source, _ = ignition_endpoints(PA30Fit(), number, upper)
        start = Station("magneto takeoff", _vec(source), (-1.0, 0.0, 0.0))
        target, approach = _connector(I.CYLINDERS[number], cylinder_assembly.spark_connector(1 if upper else -1))
        tip = target + approach * 0.18
        # The end station comes from the cylinder's plug port and the elbow's arm, never from the wire itself: a lead
        # that stops short of its plug or elbow, or arrives crooked, must show as a miss.
        if upper:
            end = Station("plug terminal", _vec(tip), _vec(-approach))
        else:
            corner = tip + approach * FF.HARNESS_ELBOW_DROP
            end = Station("lower terminal elbow", _vec(corner), _vec(arm[number]))
        bank = I.CYLINDERS[number].bank_sign
        hold = holds[(bank, upper)]
        # Two leads share each loop clamp, side by side at HARNESS_LEAD_HALF_PITCH either side of its centre.
        via = (Station("loop clamp", _vec(hold - bd.Vector(0, 0, 0.4)), (1.0, 0.0, 0.0),
                       tol=FF.HARNESS_LEAD_HALF_PITCH + 0.5),)
        leads.append(Lead(label, FF.HARNESS_LEAD_OD, sample_wire(wire, 1.0), start, end, via,
                          hot_exempt=(_vec(tip), IO320_HOT_EXEMPT),
                          solid=sweep(label, wire, FF.HARNESS_LEAD_OD, 0.0, "#303338")))
    for tag, bank, upper, centre in FF.harness_clamp_holds():
        members = frozenset(f"Harness_lead_cyl_{n}_{'upper' if upper else 'lower'}"
                            for n, st in I.CYLINDERS.items() if st.bank_sign == bank)
        zones.append(SharedZone(f"loop clamp {tag}", _vec(centre), 45.0, members, 0.0))
    return leads, zones


def _io320_context() -> dict[str, list]:
    from scripts.check_io320_plumbing import _build_engine_context
    from scripts.stored_parts import engine_groups

    groups = {"engine": engine_groups("io320_b1a_plumbing_engine_context", _build_engine_context)["context"]}
    groups.update(engine_groups("io320_pa30_harness_audit_installation_v1", _io320_installation))
    return groups


def _io320_installation() -> dict[str, list]:
    from powerplants import firewall_forward as FF
    from powerplants.layouts import PA30

    return {"pa30:installation": _flatten(FF.installation(PA30))}


def audit_io320(limits: Limits):
    from powerplants import firewall_forward as FF

    leads, zones = _io320_leads()
    groups = _io320_context()
    groups["harness"] = [*FF.harness_clamps(), *[e for _, e in FF.harness_plug_elbows()]]
    parts, hot = split_context(groups, IO320_EXHAUST)  # exhaust is a part too: see `split_context`
    print(f"Context: {len(parts)} parts, {len(hot)} of them exhaust", flush=True)
    return audit("IO-320-B1A (PA-30)", leads, zones=zones, parts=parts, exhaust=hot, allowances=IO320_ALLOWANCES,
                 known=IO320_KNOWN, limits=limits, remember=_measurements())


def _o320_engines() -> dict:
    """`o320-<suffix>` for every other O-320 of the family registry: the D2J's harness audit with that engine's
    magnetos and parts, in the same C172P bay (the routes were made there)."""
    from functools import partial

    from families.lycoming_parallel_valve.variants import VARIANTS

    return {f"o320-{eid.removeprefix('lycoming_o320_')}": partial(audit_d2j, engine_id=eid)
            for eid in VARIANTS if eid.startswith("lycoming_o320_") and eid != D2J_ID}


ENGINES = {"o320-d2j": audit_d2j, "io320-b1a": audit_io320, **_o320_engines()}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--engine", choices=sorted(ENGINES), required=True)
    ap.add_argument("--json", type=Path)
    args = ap.parse_args(argv)
    t = time.monotonic()
    report = ENGINES[args.engine](Limits())
    data = report.to_dict()
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(data, indent=2))
    for f in sorted(report.findings, key=lambda f: (f.status == "pass", f.check, f.subject)):
        if f.status != "pass":
            print(f"  {f.status.upper():10s} {f.check:18s} {f.subject:70s} {f.value:9.3f} (limit {f.limit}) {f.note}")
    for k in report.stale_known:
        print(f"  STALE known failure (no longer fails, remove it): {k.check} {k.subject} ({k.issue})")
    c = data["counts"]
    if report.measured:
        print(f"Measurements: {report.measured}")
    print(f"{report.engine}: {c['pass']} pass, {c['fail']} fail, {c['known_fail']} known in "
          f"{time.monotonic() - t:.0f} s")
    if report.passed:
        print("PASS")
    else:
        print(f"FAIL: {len(report.failures)} finding(s), {len(report.stale_known)} stale known failure(s)")
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
