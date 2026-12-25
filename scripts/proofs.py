"""Measurements kept by what was measured, so a pair of parts that many engines share is measured once (#481).

A key holds everything the answer depends on: the fingerprints of the shapes (geometry and placement), the motion, the
settings, and the source of the code that measures. A changed shape or checker therefore has no stored answer. What is
kept is the measurement, never "passed": every run judges it again against its own limits.

`CAD_PROOFS=0` measures everything afresh. The scheduled CI run does that, and `Proofs.put` then refuses an answer that
differs from the stored one.
"""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import sqlite3
from pathlib import Path
from typing import Iterable

from scripts.geometry_cache import cache_dir

FORMAT = 1


def code_of(*modules) -> str:
    """The source of the modules that measure, and the libraries that do the arithmetic."""
    digest = hashlib.sha256()
    for module in modules:
        digest.update(Path(module.__file__).read_bytes())
    for package in ("numpy", "scipy", "manifold3d", "build123d", "cadquery-ocp-novtk", "cadquery-ocp"):
        try:
            digest.update(f"{package}={importlib.metadata.version(package)}".encode())
        except importlib.metadata.PackageNotFoundError:
            continue
    return digest.hexdigest()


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
                if stored != text:
                    raise RuntimeError(f"{self.kind}: the stored measurement {stored} is not what was measured now, {text}")

    def __del__(self) -> None:
        if hasattr(self, "_db"):
            self._db.close()

    def __str__(self) -> str:
        return f"{self.kind}: {self.known} known, {self.measured} measured"
