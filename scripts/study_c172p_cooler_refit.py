"""Re-anchor archive poles and screen angle/standoff/routing changes against MEDIS."""
import argparse
from math import comb
from pathlib import Path
import json

import numpy as np
from scipy.optimize import differential_evolution
from scipy.spatial import cKDTree

from scripts.check_c172p_oil_cooler_study import _context
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_oil_cooler_study import _CANDIDATES, cooler_routes
from scripts.check_memo import run_memo

lo, hi = np.array([-830, -490, -285]), np.array([-504, 180, 330])


def cloud(parts):
    rng = np.random.default_rng(37)
    samples = []
    for part in parts:
        bounds = part.bounding_box()
        if np.any(np.array(tuple(bounds.min)) > hi) or np.any(np.array(tuple(bounds.max)) < lo):
            continue
        vertices, indices = part.tessellate(1.0, 0.20)
        if not indices:
            continue
        vertices = np.array([tuple(v) for v in vertices])
        triangles = vertices[indices]
        a, b, c = triangles[
            (triangles.min(axis=1) <= hi).all(axis=1) & (triangles.max(axis=1) >= lo).all(axis=1)
        ].transpose(1, 0, 2)
        count = np.minimum(np.ceil(np.linalg.norm(np.cross(b-a, c-a), axis=1) / 50), 100).astype(int)
        index = np.repeat(np.arange(len(count)), count)
        f = np.sqrt(rng.random(len(index)))[:, None]
        g = rng.random(len(index))[:, None]
        pts = np.vstack((vertices, a[index]*(1-f)+b[index]*f*g+c[index]*f*(1-g)))
        samples.append(pts[(pts >= lo).all(axis=1) & (pts <= hi).all(axis=1)])
    return cKDTree(np.concatenate(samples))


def basis(n):
    p = np.linspace(0, 1, 71)
    return np.column_stack([comb(n, i) * p**i * (1-p)**(n-i) for i in range(n+1)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    with run_memo():
        context = _context()
        routes = cooler_routes()
    print('built', flush=True)
    previous = None
    results = []
    for route, (_, _, angle, inlet, outlet, interior), length_goal, port_suffix in zip(
        routes, _CANDIDATES, (690.88, 777.24), ('Top_Out', 'Lower_Tee'), strict=True
    ):
        parts = [p for group in context.values() for p in group if not p.label.endswith(port_suffix)]
        mesh = cloud(parts)
        print(route.flow, 'cloud points', mesh.n, flush=True)
        interior = np.asarray(interior)
        degree = len(interior) + 3
        b, b1, b2 = basis(degree), basis(degree - 1), basis(degree - 2)
        seat, end = np.array(tuple(route.seat)), np.array(tuple(route.curve @ 1))
        end_direction = np.array(tuple(route.cooler_direction))

        def evaluate(values):
            clock, standoff, h1, h2 = values[:4]
            axis = np.array([0, -np.cos(clock), np.sin(clock)])
            start = seat + [-standoff, 0, 0] + 23 * axis
            poles = np.vstack((start, start + h1 * axis,
                              interior + np.array(values[4:]).reshape(-1, 3), end + h2 * end_direction, end))
            points = b @ poles
            slope = degree * b1 @ np.diff(poles, axis=0)
            acc = degree * (degree - 1) * b2 @ np.diff(poles, n=2, axis=0)
            bend = 1 / (np.linalg.norm(np.cross(slope, acc), axis=1) / np.linalg.norm(slope, axis=1)**3).max()
            length = np.linalg.norm(np.diff(points, axis=0), axis=1).sum()
            corner = seat + [-standoff, 0, 0]
            # The engine elbow body: shoulder from 10 mm off the land to its corner, then the outlet leg.
            elbow = np.vstack((seat + np.outer(np.linspace(10, standoff, 6), [-1, 0, 0]),
                               corner + np.outer(np.linspace(0, 23, 5), axis)))
            return points, bend, length, poles, elbow

        def loss(values):
            points, bend, length, _, elbow = evaluate(values)
            route_gap = mesh.query(points)[0]
            elbow_gap = mesh.query(elbow)[0]
            wrench_gap = mesh.query(points[:5])[0]
            pair_gap = previous.query(points)[0] if previous is not None else 100.0
            return (
                0.025 * (length-length_goal)**2 + 0.09 * max(121-bend, 0)**2
                + 1.5*np.square(np.maximum(16-route_gap, 0)).sum()
                + 3.0*np.square(np.maximum(18-wrench_gap, 0)).sum()
                + 3.0*np.square(np.maximum(11-elbow_gap, 0)).sum()
                + 1.4*np.square(np.maximum(31-pair_gap, 0)).sum()
                + 0.0006*np.square(values[4:]).sum()
            )

        seed = np.r_[np.deg2rad(angle), 24.0, inlet, outlet, np.zeros(interior.size)]
        bounds = [(np.deg2rad(angle)-1.55, np.deg2rad(angle)+1.55), (24, 66), (40, 260), (40, 260)]
        bounds.extend([(-105, 105)]*interior.size)
        optimization = differential_evolution(loss, bounds, x0=seed, seed=37, maxiter=120, popsize=7, polish=True)
        points, bend, length, poles, elbow = evaluate(optimization.x)
        previous = cKDTree(points)
        result = dict(flow=route.flow, parameters=optimization.x.tolist(), bend_radius_mm=bend,
                      length_mm=length, sampled_gap_mm=float(mesh.query(points)[0].min()),
                      sampled_elbow_gap_mm=float(mesh.query(elbow)[0].min()),
                      control_points_mm=poles.tolist(), loss=float(optimization.fun))
        results.append(result)
        (out / 'refit.json').write_text(json.dumps(results, indent=2) + '\n')
        print(result, flush=True)


if __name__ == "__main__":
    main()
