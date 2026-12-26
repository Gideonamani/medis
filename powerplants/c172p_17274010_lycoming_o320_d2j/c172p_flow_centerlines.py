"""CAD centerlines that drive the C172P system-flow clips, engine world mm (+X forward, +Y port, +Z up).

Every conduit cue in a C172P flow clip is sampled here from the same build123d path that sweeps its hose, tube
or lead, so the cue stays on the hardware (`skills/engine-system-visuals/SKILL.md` Stage 4.5: ribbon within
0.5 mm of its host centreline). Internal passages that are not modelled (galleries, the cooler core) are not
here: `scripts/web_system_flows.py` draws those as illustrative cues and says so in the clip.
"""
from __future__ import annotations

import math
from functools import cache

import build123d as bd

# Sampling: each edge is cut into chords that subtend at most `MAX_TURN_DEG` of its tangent and are at most
# `MAX_CHORD` long, spaced evenly along turn plus length so no chord alternates long and short. A ribbon on the
# samples then stays within a fraction of a millimetre of the hose and passes the 18 degree smoothness gate.
FINE_STEP = 0.2  # mm between the fine samples an edge is measured on
MAX_TURN_DEG = 6.0
MAX_CHORD = 30.0  # mm
ELBOW_R = 4.0  # mm, centreline turn inside the lower-plug terminal elbows (`illustrative`)
COOLER_ELBOW_R = 8.0  # mm, centreline turn inside the MS20823-8 engine elbows and the 8406R fittings (`illustrative`)
EXHAUST_PORT_DEPTH = 25.0  # mm the exhaust cue starts up the head's port, above the flange face (`illustrative`)
MUFFLER_TURN_R = 20.0  # mm, turn of the gas path inside the muffler barrel toward the tailpipe (`illustrative`)
TAILPIPE_PLUME = 80.0  # mm the gas cue runs on past the tailpipe tip, into the air below the cowl (`illustrative`)
WRAP_STEP_DEG = 5.0  # degrees of arc between the samples of the cabin-heat wrap around the muffler barrel


def _edge_points(edge: bd.Edge) -> list[bd.Vector]:
    if edge.geom_type == bd.GeomType.LINE:
        return [edge @ 0, edge @ 1]
    length = edge.length
    n = max(2, math.ceil(length / FINE_STEP))
    fine = [edge.position_at(length * i / n, bd.PositionMode.LENGTH) for i in range(n + 1)]
    # Cumulative measure: one unit per MAX_TURN_DEG of tangent turn plus one per MAX_CHORD of length.
    measure = [0.0]
    prev = None
    for p, q in zip(fine, fine[1:]):
        step = q - p
        turn = 0.0
        if step.length > 1e-12:
            u = step.normalized()
            if prev is not None:
                turn = math.degrees(math.acos(max(-1.0, min(1.0, u.dot(prev)))))
            prev = u
        measure.append(measure[-1] + turn / MAX_TURN_DEG + step.length / MAX_CHORD)
    count = max(1, math.ceil(measure[-1]))
    picks, k = [fine[0]], 0
    for j in range(1, count):
        target = measure[-1] * j / count
        while measure[k + 1] < target:
            k += 1
        picks.append(fine[k + 1])
    picks.append(fine[-1])
    return picks


def sample_path(path) -> list[tuple[float, float, float]]:
    """Sparse points on a build123d Edge or Wire, edge by edge (see `_edge_points`)."""
    edges = path.edges() if isinstance(path, bd.Wire) else [path]
    pts: list[bd.Vector] = []
    for edge in edges:
        e_pts = _edge_points(edge)
        if pts and (pts[-1] - e_pts[0]).length > 1e-3:
            e_pts = e_pts[::-1]
        if pts and (pts[-1] - e_pts[0]).length > 1e-3:
            raise ValueError("path edges are not in order end to end")
        pts.extend(e_pts[1:] if pts else e_pts)
    return [tuple(round(v, 4) for v in p) for p in pts]


def _rounded(points: list[bd.Vector], bend_r: float) -> bd.Wire:
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_exhaust import _filleted_wire

    return _filleted_wire(points, bend_r=bend_r)


@cache
def oil_flow_centerlines() -> dict[str, list[tuple[float, float, float]]]:
    """Oil conduits in flow order: cooler supply (engine land to 8406R), the cooler fittings, return, drains.

    Keys: `oil_cooler_supply` (housing land, MS20823-8 elbow, S2495-8-0272 hose to the 8406R upper port),
    `oil_cooler_core` (upper hose end through the two fittings to the lower hose end; the straight run between the
    ports stands for the core, which is a solid envelope), `oil_cooler_return` (S2495-8-0306 hose from the lower tee
    to the MS20823-8 elbow and the housing land), `oil_drainback_{n}` (68759/68760/68761 tube, rocker-box elbow to
    the STD-2180 hose on the sump), and two lists of fixed points: `oil_main_bearings` (front, centre and rear main
    bearing centres on the crankshaft axis) and `oil_relief_valve` (the 77808 relief valve boss on the right half).
    """
    from engines.lycoming_o320_d2j import interfaces as I
    from engines.lycoming_o320_d2j.subassemblies.accessories_and_plumbing import drain_tube_path
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_ports as CP
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_oil_cooler_study import INSTALLED_REFIT, cooler_routes

    routes = {r.flow: r for r in cooler_routes(INSTALLED_REFIT)}
    out: dict[str, list[tuple[float, float, float]]] = {}
    for flow, route in routes.items():
        elbow = sample_path(_rounded([route.seat, route.corner, route.curve @ 0], COOLER_ELBOW_R))
        hose = sample_path(route.curve)
        line = elbow + hose[1:]  # engine land to cooler, the hose's own direction
        out[f"oil_cooler_{flow.lower()}"] = line if flow == "Supply" else line[::-1]

    ends = {flow: bd.Vector(*CP.cooler_hose_end(flow)) for flow in routes}
    corners = {flow: bd.Vector(*CP.cooler_port(flow).frame.origin) for flow in routes}
    core = [ends["Supply"], corners["Supply"], corners["Return"], ends["Return"]]
    out["oil_cooler_core"] = sample_path(_rounded(core, COOLER_ELBOW_R))
    for n in (1, 2, 3, 4):
        out[f"oil_drainback_{n}"] = sample_path(drain_tube_path(n))
    # Fixed points for the pressure side inside the crankcase (Lycoming 60294-7 Fig. 2-3): the three main
    # bearing centres on the crankshaft axis, front to rear, and the oil pressure relief valve boss.
    out["oil_main_bearings"] = [(float(x), 0.0, 0.0) for x in (I.X_FRONT_MAIN_CENTER, I.X_CENTER_MAIN_CENTER,
                                                               I.X_REAR_MAIN_CENTER)]
    out["oil_relief_valve"] = [tuple(float(v) for v in I.OIL_RELIEF_BOSS_XYZ)]
    return out


@cache
def fuel_flow_centerlines() -> dict[str, list[tuple[float, float, float]]]:
    """Fuel and induction conduits in flow order.

    Keys: `fuel_hose` (S2495-8-0184, 0756005-8 strainer outlet to the MA-4SPA fuel inlet), `cold_air_hose`
    (S2282-2, filter pan to the airbox cold collar) and `induction_pipe_{n}` (74084 pipe, sump coupling to the
    cylinder head intake port).
    """
    from engines.lycoming_o320_d2j.subassemblies.accessories_and_plumbing import induction_pipe_path
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_ducting import cold_air_hose_path
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_plumbing import fuel_hose_path

    out = {"fuel_hose": sample_path(fuel_hose_path()), "cold_air_hose": sample_path(cold_air_hose_path())}
    for n in (1, 2, 3, 4):
        out[f"induction_pipe_{n}"] = sample_path(induction_pipe_path(n))
    return out


@cache
def fuel_flow_anchors() -> dict[str, tuple[float, float, float]]:
    """Fixed points the illustrative fuel and induction cues run between, engine world mm.

    `strainer_inlet` (firewall face at the strainer top body), `strainer_bowl` (bowl centre), `carb_bottom` (MA-4SPA
    lower flange centre, where airbox air enters), `carb_top` (upper flange centre, under the sump carb pad),
    `carb_fuel_inlet` (inlet fitting port), `airbox_cold_collar` and, per cylinder, `sump_outlet_{n}` (78914 intake
    connection end) and `intake_port_out_{n}` (head port, unit vector pointing out of the head).
    """
    from engines.lycoming_io320_b1a.assemblies.pa30_routes import _connector
    from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly
    from engines.lycoming_o320_d2j import interfaces as I
    from engines.lycoming_o320_d2j.subassemblies import carburetor_ma4spa as CARB
    from engines.lycoming_o320_d2j.subassemblies.oil_sump_lw10828 import induction_outlet
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_ducting import _cold_hose_collars
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_plumbing import FIREWALL_FWD_X, PL

    def t(v):
        return tuple(round(float(c), 4) for c in v)

    yc, zc = PL["strainer_center_y"].value, PL["strainer_center_z"].value
    out = {
        "strainer_inlet": (FIREWALL_FWD_X, yc, zc + 34.0),
        "strainer_bowl": (FIREWALL_FWD_X + 44.0, yc, zc - 16.0),
        "carb_bottom": t(CARB.carb_inlet()[0]),
        "carb_top": (CARB.CARB_PAD_X, 0.0, CARB.CARB_TOP_Z),
        "carb_fuel_inlet": t(CARB.carb_fuel_inlet()[0]),
        "airbox_cold_collar": t(_cold_hose_collars()[2]),
    }
    for n, station in I.CYLINDERS.items():
        out[f"sump_outlet_{n}"] = t(induction_outlet((n - 1) // 2, station.bank_sign))
        _, outward = _connector(station, cylinder_assembly.intake_connector())
        out[f"intake_port_out_{n}"] = t(outward.normalized())
    return out


@cache
def ignition_flow_centerlines() -> dict[str, list[tuple[float, float, float]]]:
    """The eight harness leads, magneto output socket to the spark plug, engine world mm (#170).

    Keys `ignition_lead_{n}_{upper|lower}`. Each is sampled from the wire its lead is swept along
    (`harness_lead_routes`): an upper lead ends on the plug terminal, a lower lead at its 90 degree elbow's
    corner, so a lower line continues through the elbow (radius `ELBOW_R`) onto the plug terminal.
    """
    from engines.lycoming_io320_b1a.assemblies.pa30_routes import _connector
    from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly
    from engines.lycoming_o320_d2j import interfaces as I
    from engines.lycoming_o320_d2j.subassemblies.accessories_and_plumbing import harness_lead_routes

    out: dict[str, list[tuple[float, float, float]]] = {}
    for n, upper, wire in harness_lead_routes():
        line = sample_path(wire)
        if not upper:
            target, approach = _connector(I.CYLINDERS[n], cylinder_assembly.spark_connector(-1))
            corner = bd.Vector(*line[-1])
            tangent = (corner - bd.Vector(*line[-2])).normalized()
            elbow = _rounded([corner - tangent * 2 * ELBOW_R, corner, target], ELBOW_R)
            tail = sample_path(elbow)
            line = line[:-1] + [p for p in tail if (bd.Vector(*p) - corner).dot(tangent) > -ELBOW_R]
        out[f"ignition_lead_{n}_{'upper' if upper else 'lower'}"] = line
    return out



@cache
def exhaust_flow_centerlines() -> dict[str, list[tuple[float, float, float]]]:
    """Exhaust gas paths, cylinder to air.

    Keys: `exhaust_riser_{n}` (up the head's port `EXHAUST_PORT_DEPTH`, then the 1754xxx riser's own sweep path,
    flange to the slip-clamped end at the muffler stub), `exhaust_muffler_{n}` (from that riser end along its
    1754001-25 end stub and the barrel to the tailpipe root on the barrel axis: the baffles inside are not
    modelled, so this run is illustrative) and `exhaust_tailpipe` (barrel axis down the welded tailpipe's axis and
    `TAILPIPE_PLUME` past its tip).
    """
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_exhaust as X
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_exhaust_routes as ROUTES
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_EXHAUST as EX

    mz = EX["muffler_z"].value
    top, tip = (bd.Vector(*p) for p in X.tailpipe_axis())
    root = bd.Vector(top.X, top.Y, mz)  # the tailpipe's axis where it meets the barrel axis
    out: dict[str, list[tuple[float, float, float]]] = {}
    for n in (1, 2, 3, 4):
        pts, down, inward = X._riser_waypoints(n)
        riser = sample_path(X._filleted_wire(pts, bend_r=ROUTES.RISER_BEND_R))
        port = pts[0] - down * (EXHAUST_PORT_DEPTH + 5.2)  # the wire starts 5.2 mm below the flange face
        out[f"exhaust_riser_{n}"] = [tuple(round(v, 4) for v in port)] + riser
        end = pts[-1]
        if abs(end.X - root.X) > 5.0:
            # Along the stub and the barrel toward the tailpipe, then across to its root: round the one corner.
            corner = bd.Vector(end.X, root.Y - inward.Y * 2.5 * MUFFLER_TURN_R, mz)
            path = _rounded([end, corner, root], MUFFLER_TURN_R)
        else:  # a forward stub lines up with the tailpipe: straight along the barrel
            path = bd.Polyline(end, root)
        out[f"exhaust_muffler_{n}"] = sample_path(path)
    axis = (tip - top).normalized()
    out["exhaust_tailpipe"] = sample_path(bd.Polyline(root, top, tip, tip + axis * TAILPIPE_PLUME))
    return out


def _muffler_wrap_path(phi_start_deg: float, phi_end_deg: float, y_start: float, y_end: float) -> list[tuple[float, float, float]]:
    """Helix through the middle of the gap between the muffler barrel and its shroud, engine world mm.

    `phi` is measured about the shared muffler/shroud axis from +X toward +Z, the angle `_shroud_collar` uses for the
    collars; the station runs linearly from `y_start` to `y_end` along the axis.
    """
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_exhaust import muffler_shroud_annulus

    gap = muffler_shroud_annulus()
    n = max(2, math.ceil(abs(phi_end_deg - phi_start_deg) / WRAP_STEP_DEG))
    pts = []
    for i in range(n + 1):
        u = i / n
        phi = math.radians(phi_start_deg + (phi_end_deg - phi_start_deg) * u)
        pts.append((gap["x"] + gap["r_mid"] * math.cos(phi), y_start + (y_end - y_start) * u,
                    gap["z"] + gap["r_mid"] * math.sin(phi)))
    return pts


@cache
def environmental_flow_centerlines() -> dict[str, list[tuple[float, float, float]]]:
    """Cabin-heat and carb-heat SCAT duct centrelines, plus the cabin-heat wrap around the muffler, in flow order, engine world mm (#170 Wave 2).

    Keys: `cabin_fresh_scat` (S1053K20T18.50, rear baffle collar to 0554001-9 shroud inlet),
    `cabin_hot_scat` (S1053K24T27.00, 0554001-9 shroud outlet to 0753011-1 firewall valve box),
    `carb_heat_scat` (S1053K20T, No. 3 riser shroud to 0552164-4 airbox hot collar), and the two cues for the air
    inside the shroud (`illustrative`: the gap is not baffled): `muffler_wrap_direct`, the short way from the fresh
    collar to the hot collar, and `muffler_wrap_coil`, the long way round the barrel. Both run through the middle of
    the gap between the 1754001-25 barrel and the 0554001-9 shroud wall, so they touch neither.
    """
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_exhaust as EXH
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_ducting import (
        cabin_fresh_scat_path, cabin_hot_scat_path, carb_heat_scat_path,
    )

    fresh = (EXH.FRESH_INLET_PHI_DEG, EXH.FRESH_INLET_Y)
    hot = (EXH.HOT_OUTLET_PHI_DEG, EXH.HOT_OUTLET_Y)
    return {
        "cabin_fresh_scat": sample_path(cabin_fresh_scat_path()),
        "cabin_hot_scat": sample_path(cabin_hot_scat_path()),
        "carb_heat_scat": sample_path(carb_heat_scat_path()),
        "muffler_wrap_direct": _muffler_wrap_path(fresh[0], hot[0], fresh[1], hot[1]),
        # Away from the short way: the angle falls from the fresh collar to the hot collar less a full turn.
        "muffler_wrap_coil": _muffler_wrap_path(fresh[0], hot[0] - 360.0, fresh[1], hot[1]),
    }


@cache
def controls_flow_centerlines() -> dict[str, list[tuple[float, float, float]]]:
    """Bowden engine control cable centrelines (firewall -> cockpit-commanded lever) and the tachometer cable's (engine ->
    firewall), engine world mm (#170 Wave 2).

    Keys: `throttle_cable`, `mixture_cable`, `carb_heat_cable`, `tachometer_cable`.
    """
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_engine_accessories import tach_cable_path
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_plumbing import control_cable_paths

    paths = control_cable_paths()
    return {
        "throttle_cable": sample_path(paths["throttle"]),
        "mixture_cable": sample_path(paths["mixture"]),
        "carb_heat_cable": sample_path(paths["carb_heat"]),
        "tachometer_cable": sample_path(tach_cable_path()),
    }


__all__ = [
    "controls_flow_centerlines", "environmental_flow_centerlines", "exhaust_flow_centerlines",
    "fuel_flow_anchors", "fuel_flow_centerlines", "ignition_flow_centerlines",
    "oil_flow_centerlines", "sample_path",
]
