#!/usr/bin/env python3
"""Fit the points each PA-24-250 air hose passes between its two ends, and print them for `HOSE_POINTS` in spec.py.

    .venv/bin/python scripts/fit_pa24_air_hoses.py build/pa24_review/pa24_closed.glb [hose ...]

The obstacles are the parts of a reviewed GLB, with the shroud and the firewall fittings built fresh. The fuel pump's tube `blast` is fitted on its own, after the rest. A hose is kept
`CLEAR` mm from them and from the hoses before it, bends no tighter than `BEND` times its width, and comes as near as it can to the length
Piper prints. Takes about a minute.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import minimize

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import castings as C  # noqa: E402
from core.routing.passage import build_grid, mesh_from_shape  # noqa: E402
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_air_hoses as AH, pa24_exhaust as EX, pa24_firewall_openings as FO, pa24_housing_datums as H, pa24_ignition_leads as IL, pa24_pump_shroud as PS  # noqa: E402
from scripts.glb_instancing import _node_matrix, _rest, parse, read  # noqa: E402

CLEAR, BEND, STEP, FREE_END = 10.0, 1.1, 4.0, 32.0
SHAFT_TRAVEL = 160.0  # a control-wheel shaft slides forward: check_pa24_firewall_paths.py asks for 150
#: Not obstacles: hoses themselves, the shroud (built fresh), and the leads, which are routed after the hoses.
LEFT_OUT = re.compile(r"Muffler_Shroud|^AirHoses__|^IgnitionLeads__|^Ignition__(67U\d+_Lead|.*(Clip|Tie|TIE))")
#: The fuel pump's blast tube is fitted last, between everything else: only itself and the lines that give way to it are no obstacle.
LEFT_OUT_BLAST = re.compile(r"^AirHoses__(22502-21|Hose_Clamp_blast)|^IgnitionLeads__.*Lead_|^PumpShroud__|^Fuel__STD-(33|1882)|^Lines__(455177|17766-20_Hose_Fuel_Pumps_To_Outlet|Hose_End_fuel_outlet)")

# Where each search starts, chosen from photos A2 and A3 and Fig. 13B.
FIRST_GUESS = {
    "fresh_right": [[-760, -330, 60], [-850, -374, 50], [-940, -375, 0]],
    "fresh_left": [[-805, 303, 56], [-872, 280, 5]],
    "heat_right": [[-822, -260, -45], [-822, -350, -75], [-880, -470, -95]],
    "heat_left": [[-930, 347, 1], [-932, 397, -44]],
    "carb": [[-472, -302, -374], [-410, -190, -480]],
    "fresh_air_right": [[-698, -317, -439], [-820, -440, -390]],
    "fresh_air_left": [[-765, 291, -433], [-871, 390, -384]],
    "defrost": [[-885, 128, 65], [-880, 190, 150], [-930, 130, 185]],
    "blast": [[-770, 190, 50], [-845, 205, -20], [-850, 185, -95]],
}


def triangles(glb: Path) -> dict[str, list[np.ndarray]]:
    """Every part's triangles in engine axes, mm."""
    doc, binary = parse(glb.read_bytes())
    out: dict[str, list[np.ndarray]] = {}

    def visit(index: int, above: np.ndarray, name: str) -> None:
        node = doc["nodes"][index]
        here = above @ _node_matrix(*(np.asarray(v, float)[None] for v in _rest(node)))[0]
        name = node.get("name") or name
        if "mesh" in node:
            for prim in doc["meshes"][node["mesh"]]["primitives"]:
                at = read(doc, binary, prim["attributes"]["POSITION"]) @ here[:3, :3].T + here[:3, 3]
                at = np.stack([at[:, 0], -at[:, 2], at[:, 1]], axis=1) * 1000.0  # glTF stands on Y, in metres
                out.setdefault(name, []).append(at[read(doc, binary, prim["indices"]).ravel()].reshape(-1, 3, 3))
        for child in node.get("children", []):
            visit(child, here, name)

    for root in doc["scenes"][0]["nodes"]:
        visit(root, np.eye(4), "")
    return out


def shaft_travel() -> list:
    """The room the two control-wheel shafts need in front of the firewall."""
    place = H.airframe_placement(H.TRIAL_PLACEMENT)
    return [place * C.cyl_x(o.x, o.x + SHAFT_TRAVEL, o.dia, o.y, o.z) for o in FO.firewall_openings()[3] if o.name.startswith("Control_Shaft")]


def obstacles(glb: Path, blast: bool = False) -> list[np.ndarray]:
    if blast:
        kept = [mesh for name, meshes in triangles(glb).items() if not LEFT_OUT_BLAST.search(name) for mesh in meshes]
        return [*kept, *(mesh_from_shape(s, 0.5) for s in (PS._shroud(), *IL._cables(), *shaft_travel()))]
    kept = [mesh for name, meshes in triangles(glb).items() if not LEFT_OUT.search(name) for mesh in meshes]
    return [*kept, *(mesh_from_shape(part, 0.5) for part in (EX._muffler_shroud(), *shaft_travel()))]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("glb", type=Path)
    parser.add_argument("hoses", nargs="*")
    args = parser.parse_args()
    grid = build_grid(obstacles(args.glb, args.hoses == ["blast"]), (-1120, -560, -560), (-380, 560, 230), STEP)  # xyz-ok: the engine bay
    done: list[tuple[np.ndarray, float]] = []
    for name in args.hoses or [n for n in AH.HOSES if n != "blast"]:
        hose = AH.HOSES[name]
        a, b = AH.ports()[hose.start], AH.ports()[hose.end]
        od = AH.outside_diameter(name)
        target = hose.catalogue_mm

        def measure(x: np.ndarray, a=a, b=b, od=od):
            line, last = AH.curve(a, b, x.reshape(-1, 3))
            t = np.linspace(0.0, last, 160)
            points, d1, d2 = line(t), line(t, 1), line(t, 2)
            bend = np.linalg.norm(d1, axis=1) ** 3 / np.maximum(np.linalg.norm(np.cross(d1, d2), axis=1), 1e-9)
            s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
            room = map_coordinates(grid.clearance, ((points - grid.origin) / grid.h).T, order=1, cval=0.0) - od / 2
            for other, width in done:
                room = np.minimum(room, np.linalg.norm(points[:, None] - other[None], axis=2).min(axis=1) - (od + width) / 2)
            return points, bend, s[-1] + 2 * AH.overlap(), room[(s > FREE_END) & (s < s[-1] - FREE_END)]

        def cost(x: np.ndarray, od=od, target=target, measure=measure) -> float:
            _, bend, total, room = measure(x)
            wanted = 0.04 * abs(total - target) if target else 0.02 * total
            return 3 * np.maximum(CLEAR - room, 0).sum() + 40 * np.maximum(BEND * od - bend, 0).mean() + wanted + 0.3 * od * np.abs(np.diff(1 / bend)).sum()

        best = minimize(cost, np.array(FIRST_GUESS[name], float).ravel(), method="Powell", options={"maxfev": 2500, "xtol": 0.3, "ftol": 1e-4})
        points, bend, total, room = measure(best.x)
        done.append((points, od))
        via = tuple(tuple(float(round(c, 1)) for c in p) for p in best.x.reshape(-1, 3))
        print(f'    "{name}": {via},  # xyz-ok: fitted path, scripts/fit_pa24_air_hoses.py | {total:.0f} mm long (Piper: {f"{target:.0f}" if target else "not printed"}), {room.min():.1f} mm clear, tightest bend {bend.min() / od:.2f} x width', flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
