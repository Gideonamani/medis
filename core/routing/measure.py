"""What the harness audit measures: exact gaps and overlaps, and distances to sampled surfaces. No rule or limit is here:
the stored measurements are keyed on this file (`scripts/proofs.py`), so a changed rule judges them again as they are."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
import multiprocessing
import os
import pickle
import tempfile
from typing import Any, Sequence

import numpy as np
from scipy.spatial import cKDTree

from core.shape_print import fingerprint, loaded


class Measure:
    """The gap and overlap of a lead and other shapes, each measured once: `remember` (`scripts.proofs.Proofs`)
    keeps them under the shapes' fingerprints, and `gaps` measures what it does not know in several processes."""

    def __init__(self, remember=None, workers: int | None = None):
        self.remember, self.workers = remember, workers
        self._prints: dict[int, str] = {}
        self._gaps: dict[tuple[int, int], float] = {}
        self._surfaces = None

    def _key(self, what: str, a, b) -> bytes:
        for shape in (a, b):
            if id(shape) not in self._prints:
                self._prints[id(shape)] = fingerprint(shape)
        return self.remember.key(what, self._prints[id(a)], self._prints[id(b)])

    def gaps(self, pairs: Sequence[tuple[Any, Any]]) -> None:
        """Measure or look up the gap of every pair now, so that `gap` answers at once."""
        keys = [self._key("gap", a, b) for a, b in pairs] if self.remember else []
        known = self.remember.get(set(keys)) if self.remember else {}
        todo = [n for n in range(len(pairs)) if not self.remember or keys[n] not in known]
        found = dict(zip(todo, _distances([pairs[n] for n in todo], self.workers)))
        if self.remember:
            self.remember.put({keys[n]: gap for n, gap in found.items()})
        for n, (a, b) in enumerate(pairs):
            self._gaps[id(a), id(b)] = found[n] if n in found else known[keys[n]]

    def gap(self, a, b) -> float:
        return self._gaps[id(a), id(b)]

    def nearest_surface(self, points: np.ndarray, surfaces: dict[str, Any]) -> tuple[float, int, str]:
        """The smallest distance from `points` to any of `surfaces` (`Surface`, or points on one), which point, which surface."""
        labels = list(surfaces)
        key = self.remember and self.remember.key("surface", points.round(6).tolist(), [(k, surfaces[k].fingerprint) for k in labels])
        known = self.remember.get([key]) if self.remember else {}
        if key not in known:
            if self._surfaces is None or self._surfaces[0] is not surfaces:
                clouds = [np.asarray(getattr(surfaces[k], "points", surfaces[k])) for k in labels]
                owner = np.concatenate([np.full(len(c), n) for n, c in enumerate(clouds)])
                self._surfaces = surfaces, cKDTree(np.concatenate(clouds)), owner
            _, tree, owner = self._surfaces
            distance, nearest = tree.query(points)
            at = int(np.argmin(distance))
            known = {key: [float(distance[at]), at, labels[owner[nearest[at]]]]}
            if self.remember:
                self.remember.put(known)
        return tuple(known[key])

    def overlap(self, a, b) -> float:
        if not self.remember:
            return _overlap(loaded(a), loaded(b))
        key = self._key("overlap", a, b)
        known = self.remember.get([key])
        if key not in known:
            known = {key: _overlap(loaded(a), loaded(b))}
            self.remember.put(known)
        return known[key]


_SHAPES: list = []


def _open_shapes(path: str) -> None:
    with open(path, "rb") as stored:
        _SHAPES[:] = pickle.load(stored)


def _distance(pair: tuple[int, int]) -> float:
    return _SHAPES[pair[0]].distance_to(_SHAPES[pair[1]])


def _distances(pairs: list[tuple[Any, Any]], workers: int | None = None) -> list[float]:
    """The exact distance of every pair, in several processes when there are many."""
    if len(pairs) < 40 or workers == 1:
        return [loaded(a).distance_to(loaded(b)) for a, b in pairs]
    import build123d as bd

    shapes = {id(s): s for pair in pairs for s in pair}
    at = {k: n for n, k in enumerate(shapes)}
    plain = [(bd.Solid if len(s.solids()) == 1 else bd.Compound)(s.wrapped) for s in map(loaded, shapes.values())]
    with tempfile.NamedTemporaryFile(suffix=".pkl", delete=False) as out:
        pickle.dump(plain, out)
    try:
        with multiprocessing.get_context("spawn").Pool(workers or os.cpu_count() or 1, _open_shapes, (out.name,)) as pool:
            return pool.map(_distance, [(at[id(a)], at[id(b)]) for a, b in pairs], chunksize=4)
    finally:
        os.unlink(out.name)


def _overlap(a, b) -> float:
    common = a & b
    return sum(s.volume for s in common.solids()) if common is not None else 0.0


def sample_surface(solid, step: float = 1.0, tolerance: float = 0.2) -> np.ndarray:
    """Points on a solid's surface, no more than `step` mm apart (tessellated to `tolerance`)."""
    from core.routing.passage import _sample_triangles, mesh_from_shape

    tris = mesh_from_shape(solid, tolerance)
    return _sample_triangles(tris, step) if len(tris) else np.zeros((0, 3))


@dataclass
class Surface:
    """The points `sample_surface` puts on some solids, taken when they are asked for."""

    solids: list
    step: float

    @cached_property
    def points(self) -> np.ndarray:
        return np.concatenate([sample_surface(loaded(s), self.step) for s in self.solids])

    @property
    def fingerprint(self) -> list:
        return [self.step, *map(fingerprint, self.solids)]
