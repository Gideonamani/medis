"""Measurements kept by what was measured, so a pair of parts that many engines share is measured once (#481).

A key holds everything the answer depends on: the fingerprints of the shapes (geometry and placement), the motion, the
settings, and the source of the code that measures. A changed shape or checker therefore has no stored answer. What is
kept is the measurement, never "passed": every run judges it again against its own limits.

`CAD_PROOFS=0` measures everything afresh. The scheduled CI run does that, and `Proofs.put` then refuses an answer that
differs from the stored one.
"""

from __future__ import annotations

import atexit
import hashlib
import json
import math
import multiprocessing
import os
import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import Callable, Iterable

from core.shape_print import fingerprint
from scripts.geometry_cache import ROOT, cache_dir, enabled

FORMAT = 1


def code_of(*modules) -> str:
    """The source of the modules that measure, and the libraries they measure with."""
    digest = hashlib.sha256((ROOT / "requirements.lock").read_bytes())
    for module in modules:
        digest.update(Path(module.__file__).read_bytes())
    return digest.hexdigest()


def _same(a, b) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b or math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-6)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(map(_same, a, b))
    return a == b


class Proofs:
    """The stored measurements of one kind, e.g. `contact`. Safe for several processes at once."""

    def __init__(self, kind: str, code: str, folder: Path | None = None):
        self.kind, self._base = kind, f"{FORMAT}|{kind}|{code}"
        self.fresh = os.environ.get("CAD_PROOFS", "1") == "0"
        self.known = self.measured = 0
        folder = folder or cache_dir() / "proofs"
        folder.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(folder / f"{kind}.sqlite", timeout=60)
        self._db.execute("CREATE TABLE IF NOT EXISTS proofs (key BLOB PRIMARY KEY, answer TEXT NOT NULL) WITHOUT ROWID")

    def key(self, *what) -> bytes:
        return hashlib.sha256((self._base + json.dumps(what)).encode()).digest()

    def get(self, keys: Iterable[bytes]) -> dict[bytes, object]:
        keys = list(keys)
        if self.fresh:
            return {}
        found = {}
        for at in range(0, len(keys), 500):
            some = keys[at:at + 500]
            found.update(self._db.execute(f"SELECT key, answer FROM proofs WHERE key IN ({','.join('?' * len(some))})", some))
        self.known += len(found)
        return {key: json.loads(answer) for key, answer in found.items()}

    def put(self, answers: dict[bytes, object]) -> None:
        self.measured += len(answers)
        with self._db:
            for key, answer in answers.items():
                text = json.dumps(answer)
                self._db.execute("INSERT OR IGNORE INTO proofs VALUES (?, ?)", (key, text))
                (stored,), = self._db.execute("SELECT answer FROM proofs WHERE key = ?", (key,))
                if stored != text and not _same(json.loads(stored), answer):
                    raise RuntimeError(f"{self.kind}: the stored measurement {stored} is not what was measured now, {text}")

    def __del__(self) -> None:
        if hasattr(self, "_db"):
            self._db.close()

    def __str__(self) -> str:
        return f"{self.kind}: {self.known} known, {self.measured} measured"


@lru_cache(maxsize=None)
def _opened(kind: str, source: str, folder: Path) -> Proofs:
    digest = hashlib.sha256((ROOT / "requirements.lock").read_bytes() + Path(source).read_bytes())
    proofs = Proofs(kind, digest.hexdigest(), folder)
    if multiprocessing.parent_process() is None:
        atexit.register(lambda: print(f"Measurements: {proofs}"))
    return proofs


def measured(kind: str, measure: Callable[..., object], *what):
    """``measure(*what)``, from the store when the same code measured the same shapes in the same places before.

    The key has the whole file ``measure`` is written in, so its helpers belong in that file. What else the answer
    depends on is a constant of that file, or a number or text among ``what``. The answer is what JSON holds."""
    if not enabled():
        return measure(*what)
    proofs = _opened(kind, measure.__code__.co_filename, cache_dir() / "proofs")
    key = proofs.key(measure.__qualname__, *(w if isinstance(w, (int, float, str)) else fingerprint(w) for w in what))
    found = proofs.get([key])
    if key not in found:
        found[key] = measure(*what)
        proofs.put(found)
    return found[key]


def _corners(shape) -> list[float]:
    box = shape.bounding_box()
    return [*box.min, *box.max]


def box_of(shape):
    """`shape.bounding_box()`, worked out once for the same shape in the same place."""
    import build123d as bd
    from OCP.Bnd import Bnd_Box

    box = Bnd_Box()
    box.Update(*measured("box", _corners, shape))
    return bd.BoundBox(box)


def face_count(shape) -> int:
    """`len(shape.faces())` without making a build123d face of each."""
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp
    from OCP.collections import IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher as ShapeMap

    faces = ShapeMap()
    TopExp.MapShapes_s(shape.wrapped, TopAbs_FACE, faces)
    return faces.Extent()
